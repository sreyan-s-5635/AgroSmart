"""Download and map the PlantDoc training and held-out test images."""
import re
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from pathlib import PurePosixPath


ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "dataset"
TEST_DATASET = ROOT / "plantdoc_test"
ARCHIVE_URL = "https://codeload.github.com/pratikkayal/PlantDoc-Dataset/zip/refs/heads/master"
CLASS_MAP = {
    "Apple Scab Leaf": "Apple___Apple_scab",
    "Apple leaf": "Apple___healthy",
    "Apple rust leaf": "Apple___Cedar_apple_rust",
    "Bell_pepper leaf spot": "Pepper,_bell___Bacterial_spot",
    "Bell_pepper leaf": "Pepper,_bell___healthy",
    "Blueberry leaf": "Blueberry___healthy",
    "Cherry leaf": "Cherry_(including_sour)___healthy",
    "Corn Gray leaf spot": "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn leaf blight": "Corn_(maize)___Northern_Leaf_Blight",
    "Corn rust leaf": "Corn_(maize)___Common_rust_",
    "Peach leaf": "Peach___healthy",
    "Potato leaf early blight": "Potato___Early_blight",
    "Potato leaf late blight": "Potato___Late_blight",
    "Raspberry leaf": "Raspberry___healthy",
    "Soyabean leaf": "Soybean___healthy",
    "Squash Powdery mildew leaf": "Squash___Powdery_mildew",
    "Strawberry leaf": "Strawberry___healthy",
    "Tomato Early blight leaf": "Tomato___Early_blight",
    "Tomato Septoria leaf spot": "Tomato___Septoria_leaf_spot",
    "Tomato leaf bacterial spot": "Tomato___Bacterial_spot",
    "Tomato leaf late blight": "Tomato___Late_blight",
    "Tomato leaf mosaic virus": "Tomato___Tomato_mosaic_virus",
    "Tomato leaf yellow virus": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato leaf": "Tomato___healthy",
    "Tomato mold leaf": "Tomato___Leaf_Mold",
    "Tomato two spotted spider mites leaf": "Tomato___Spider_mites Two-spotted_spider_mite",
    "grape leaf black rot": "Grape___Black_rot",
    "grape leaf": "Grape___healthy",
}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def main():
    copied = {"train": 0, "test": 0}
    existing = {"train": 0, "test": 0}
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temporary:
        archive_path = temporary.name
    try:
        with urllib.request.urlopen(ARCHIVE_URL, timeout=60) as response, open(archive_path, "wb") as destination:
            shutil.copyfileobj(response, destination)

        with zipfile.ZipFile(archive_path) as archive:
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                parts = PurePosixPath(entry.filename).parts
                if len(parts) < 4 or parts[-3] not in ("train", "test"):
                    continue
                split, source_class, filename = parts[-3], parts[-2], parts[-1]
                if PurePosixPath(filename).suffix.lower() not in IMAGE_SUFFIXES:
                    continue
                if source_class not in CLASS_MAP:
                    raise ValueError(f"PlantDoc class needs an explicit label mapping: {source_class}")

                destination_root = DATASET if split == "train" else TEST_DATASET
                target = destination_root / CLASS_MAP[source_class]
                target.mkdir(parents=True, exist_ok=True)
                safe_class = re.sub(r"[^A-Za-z0-9._-]+", "_", source_class)
                safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename)
                destination = target / f"plantdoc_{split}_{safe_class}_{safe_name}"
                if destination.exists():
                    existing[split] += 1
                    continue
                with archive.open(entry) as image, open(destination, "wb") as output:
                    shutil.copyfileobj(image, output)
                copied[split] += 1
    finally:
        os.unlink(archive_path)

    if not any(copied.values()) and not any(existing.values()):
        raise RuntimeError("No PlantDoc images were found; check the dataset folders.")
    print(
        f"PlantDoc images: added {copied['train']} train and {copied['test']} test; "
        f"already present {existing['train']} train and {existing['test']} test."
    )


if __name__ == "__main__":
    main()
