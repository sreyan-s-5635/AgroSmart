import json
import os
import tempfile
import zipfile


def build_model(class_count, size=96):
    from keras import layers, models

    def block(x, filters, separable=True):
        conv = layers.SeparableConv2D if separable else layers.Conv2D
        x = conv(filters, 3, padding="same", use_bias=False)(x)
        return layers.MaxPooling2D()(layers.ReLU()(layers.BatchNormalization(momentum=0.9)(x)))

    inputs = layers.Input((size, size, 3))
    x = layers.Rescaling(1 / 255)(inputs)
    x = layers.RandomFlip("horizontal_and_vertical")(x)
    x = layers.RandomRotation(0.1)(x)
    x = layers.RandomZoom(0.1)(x)
    x = block(x, 32, False)
    for filters in (64, 128, 192, 256):
        x = block(x, filters)
    x = layers.Dropout(0.3)(layers.GlobalAveragePooling2D()(x))
    outputs = layers.Dense(class_count, activation="softmax")(x)
    return models.Model(inputs, outputs)


def load_model_weights(model_path, names_path):
    with open(names_path, encoding="utf-8") as source:
        names = json.load(source)
    model = build_model(len(names))

    with zipfile.ZipFile(model_path) as archive, tempfile.TemporaryDirectory() as directory:
        weight_files = [name for name in archive.namelist() if name.endswith(".weights.h5")]
        if len(weight_files) != 1:
            raise ValueError("CNN archive must contain one weights file")
        weights_path = os.path.join(directory, "plant_cnn.weights.h5")
        with open(weights_path, "wb") as weights:
            weights.write(archive.read(weight_files[0]))
        model.load_weights(weights_path)

    if model.output_shape[-1] != len(names):
        raise ValueError("CNN output count does not match class names")
    return model, names


def save_model(model, names, model_path, names_path):
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    model.save(model_path)
    with open(names_path, "w", encoding="utf-8") as destination:
        json.dump(names, destination, ensure_ascii=False)
