"""Train the leaf-disease CNN from scratch. Usage: python train_cnn.py [dataset_folder] [epochs]."""
import sys
import tensorflow as tf
from cnn_model import build_model, save_model

D = sys.argv[1] if len(sys.argv) > 1 else "dataset"
EP = int(sys.argv[2]) if len(sys.argv) > 2 else 30
kw = dict(validation_split=0.2, seed=42, image_size=(96, 96), batch_size=64)
train = tf.keras.utils.image_dataset_from_directory(D, subset="training", **kw)
val = tf.keras.utils.image_dataset_from_directory(D, subset="validation", **kw)
names = train.class_names
model = build_model(len(names))
sched = tf.keras.optimizers.schedules.CosineDecay(2e-3, EP * len(train))
model.compile(tf.keras.optimizers.Adam(sched), "sparse_categorical_crossentropy", metrics=["accuracy"])
model.fit(train.prefetch(2), validation_data=val.prefetch(2), epochs=EP)
save_model(model, names, "model/plant_cnn.keras", "model/class_names.json")
print("Saved model/plant_cnn.keras with", len(names), "classes")
