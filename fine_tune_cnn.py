"""Fine-tune the included CNN with PlantDoc images. Usage: python fine_tune_cnn.py [epochs] (default 15)."""
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import tensorflow as tf

from cnn_model import load_model_weights, save_model


ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "model" / "plant_cnn.keras"
NAMES_PATH = ROOT / "model" / "class_names.json"
TRAIN_PATH = ROOT / "dataset"
TEST_PATH = ROOT / "plantdoc_test"
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def crop_accuracy(model, data, names):
    indices_by_crop = defaultdict(list)
    for index, name in enumerate(names):
        indices_by_crop[name.partition("___")[0]].append(index)

    counts = defaultdict(lambda: [0, 0])
    for images, labels in data:
        probabilities = model.predict(images, verbose=0)
        for row, label in zip(probabilities, labels.numpy()):
            label = int(label)
            crop = names[label].partition("___")[0]
            eligible = indices_by_crop[crop]
            prediction = eligible[int(np.argmax(row[eligible]))]
            counts[crop][1] += 1
            counts[crop][0] += int(prediction == label)
    return counts


class CropConditionedTrainer(tf.keras.Model):
    def __init__(self, model, class_crop_ids, crop_masks):
        super().__init__()
        self.base_model = model
        self.class_crop_ids = tf.constant(class_crop_ids, dtype=tf.int32)
        self.crop_masks = tf.constant(crop_masks, dtype=tf.float32)
        self.loss_tracker = tf.keras.metrics.Mean(name="loss")
        self.accuracy_tracker = tf.keras.metrics.Mean(name="crop_accuracy")

    @property
    def metrics(self):
        return [self.loss_tracker, self.accuracy_tracker]

    def call(self, inputs, training=False):
        return self.base_model(inputs, training=training)

    def _unpack(self, data):
        if len(data) == 3:
            return data
        images, labels = data
        return images, labels, None

    def _compute(self, images, labels, sample_weights, training):
        probabilities = self.base_model(images, training=training)
        crop_ids = tf.gather(self.class_crop_ids, labels)
        masks = tf.gather(self.crop_masks, crop_ids)
        selected = probabilities * masks
        conditional = tf.math.divide_no_nan(
            selected,
            tf.reduce_sum(selected, axis=1, keepdims=True),
        )
        losses = tf.keras.losses.sparse_categorical_crossentropy(labels, conditional)
        if sample_weights is not None:
            sample_weights = tf.cast(sample_weights, losses.dtype)
            loss = tf.reduce_sum(losses * sample_weights) / tf.reduce_sum(sample_weights)
        else:
            loss = tf.reduce_mean(losses)
        if self.base_model.losses:
            loss += tf.add_n(self.base_model.losses)
        correct = tf.cast(tf.argmax(selected, axis=1, output_type=tf.int32) == labels, tf.float32)
        return loss, correct, sample_weights

    def train_step(self, data):
        images, labels, sample_weights = self._unpack(data)
        with tf.GradientTape() as tape:
            loss, correct, sample_weights = self._compute(images, labels, sample_weights, training=True)
        gradients = tape.gradient(loss, self.base_model.trainable_variables)
        self.optimizer.apply_gradients(
            (gradient, variable)
            for gradient, variable in zip(gradients, self.base_model.trainable_variables)
            if gradient is not None
        )
        self.loss_tracker.update_state(loss)
        self.accuracy_tracker.update_state(correct, sample_weight=sample_weights)
        return {metric.name: metric.result() for metric in self.metrics}

    def test_step(self, data):
        images, labels, sample_weights = self._unpack(data)
        loss, correct, sample_weights = self._compute(images, labels, sample_weights, training=False)
        self.loss_tracker.update_state(loss)
        self.accuracy_tracker.update_state(correct, sample_weight=sample_weights)
        return {metric.name: metric.result() for metric in self.metrics}


def collect_records(root, class_indices):
    if not root.is_dir():
        raise FileNotFoundError(f"Image folder does not exist: {root}")

    records = []
    for folder in sorted(path for path in root.iterdir() if path.is_dir()):
        if folder.name not in class_indices:
            raise ValueError(f"Dataset class is missing from model class names: {folder.name}")
        for image in sorted(folder.iterdir()):
            if image.is_file() and image.suffix.lower() in IMAGE_SUFFIXES:
                records.append((str(image), class_indices[folder.name]))
    if not records:
        raise ValueError(f"No labeled images found in {root}")
    return records


def split_records(records, validation_fraction=0.2):
    by_class = defaultdict(list)
    for record in records:
        by_class[record[1]].append(record)

    rng = random.Random(42)
    training, validation = [], []
    for items in by_class.values():
        rng.shuffle(items)
        validation_count = min(len(items) - 1, max(1, round(len(items) * validation_fraction))) if len(items) > 1 else 0
        validation.extend(items[:validation_count])
        training.extend(items[validation_count:])
    if not training or not validation:
        raise ValueError("PlantDoc training data needs separate training and validation images.")
    return training, validation


def make_dataset(records, size, batch_size=32, balance_classes=False):
    paths = [record[0] for record in records]
    labels = [record[1] for record in records]
    sample_weights = None
    if balance_classes:
        counts = Counter(labels)
        class_weight = {label: len(labels) / (len(counts) * count) for label, count in counts.items()}
        sample_weights = [class_weight[label] for label in labels]
        dataset = tf.data.Dataset.from_tensor_slices((paths, labels, sample_weights))
    else:
        dataset = tf.data.Dataset.from_tensor_slices((paths, labels))
    if balance_classes:
        dataset = dataset.shuffle(len(records), seed=42, reshuffle_each_iteration=True)

    def decode(path, label, weight=None):
        image = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
        image.set_shape((None, None, 3))
        image = tf.image.resize(image, (size, size))
        return (image, label, weight) if weight is not None else (image, label)

    dataset = dataset.map(decode, num_parallel_calls=tf.data.AUTOTUNE)
    return dataset.batch(batch_size).prefetch(tf.data.AUTOTUNE)


def main():
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    if epochs < 1:
        raise ValueError("Epoch count must be at least one.")

    model, names = load_model_weights(str(MODEL_PATH), str(NAMES_PATH))
    class_indices = {name: index for index, name in enumerate(names)}
    records = collect_records(TRAIN_PATH, class_indices)
    training, validation = split_records(records)
    test_records = collect_records(TEST_PATH, class_indices)
    size = model.input_shape[1]

    train_data = make_dataset(training, size, balance_classes=True)
    validation_data = make_dataset(validation, size)
    test_data = make_dataset(test_records, size)
    baseline_by_crop = crop_accuracy(model, test_data, names)
    crops = sorted({name.partition("___")[0] for name in names})
    crop_indices = {crop: index for index, crop in enumerate(crops)}
    class_crop_ids = [crop_indices[name.partition("___")[0]] for name in names]
    crop_masks = np.zeros((len(crops), len(names)), dtype="float32")
    for index, crop_id in enumerate(class_crop_ids):
        crop_masks[crop_id, index] = 1

    trainer = CropConditionedTrainer(model, class_crop_ids, crop_masks)
    trainer.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4))
    trainer.fit(
        train_data,
        validation_data=validation_data,
        epochs=epochs,
        callbacks=[
            tf.keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=2,
                restore_best_weights=True,
            )
        ],
        verbose=2,
    )
    result_by_crop = crop_accuracy(model, test_data, names)
    before_correct = sum(correct for correct, _ in baseline_by_crop.values())
    before_total = sum(total for _, total in baseline_by_crop.values())
    after_correct = sum(correct for correct, _ in result_by_crop.values())
    after_total = sum(total for _, total in result_by_crop.values())
    print(f"PlantDoc held-out crop-filtered accuracy: {before_correct / before_total:.1%} -> {after_correct / after_total:.1%}")
    for crop, (correct, total) in sorted(result_by_crop.items()):
        before = baseline_by_crop[crop][0] / baseline_by_crop[crop][1] * 100
        after = correct / total * 100
        print(f"{crop}: crop-filtered accuracy {before:.1f}% -> {after:.1f}% ({total} photos)")
    save_model(trainer.base_model, names, str(MODEL_PATH), str(NAMES_PATH))
    print(f"Saved fine-tuned model with {len(names)} classes to {MODEL_PATH}")


if __name__ == "__main__":
    main()
