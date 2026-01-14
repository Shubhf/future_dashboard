from pathlib import Path
import zipfile

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

count = 0
for z in RAW_DIR.glob("*.zip"):
    with zipfile.ZipFile(z, "r") as zip_ref:
        zip_ref.extractall(PROCESSED_DIR)
        count += 1

print(f"Extracted {count} ZIP files into data/processed")
