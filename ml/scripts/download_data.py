"""Windows-safe dataset acquisition script for Circulate ML.

Resolution order:
1. Use existing ml/data/train.tsv
2. Locate/extract train.tsv or train.tsv.7z in repository root
3. Download via Kaggle CLI if credentials exist
4. Fall back to deterministic synthetic Mercari-like dataset
"""
from __future__ import annotations

import csv
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

ML_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ML_DIR.parent
DATA_DIR = ML_DIR / "data"
TARGET_TSV = DATA_DIR / "train.tsv"
SOURCE_MARKER = DATA_DIR / ".data_source"

SYNTHETIC_CATEGORIES = [
    ("Women/Tops & Blouses/Blouse", ["Target", "Zara", "Aritzia", "Free People", "Lululemon"], 24.0),
    ("Women/Athletic Apparel/Pants, Tights, Leggings", ["Lululemon", "Nike", "Alo Yoga", "Athleta"], 42.0),
    ("Beauty/Makeup/Face", ["Rare Beauty", "NARS", "Charlotte Tilbury", "Glossier", "Fenty Beauty"], 26.0),
    ("Beauty/Hair Care/Hair Loss & Styling", ["Dyson", "Olaplex", "K18", "Moroccanoil"], 65.0),
    ("Kids/Toys/Building Toys", ["LEGO", "Nintendo", "Melissa & Doug", "Hot Wheels"], 34.0),
    ("Electronics/Video Games & Consoles/Consoles", ["Nintendo", "Sony", "Valve", "Microsoft"], 175.0),
    ("Electronics/Cell Phones & Accessories/Headsets", ["Apple", "Sony", "Bose", "Anker"], 95.0),
    ("Men/Athletic Apparel/Jackets", ["Patagonia", "Nike", "Arc'teryx", "The North Face"], 85.0),
    ("Home/Kitchen & Dining/Small Appliances", ["KitchenAid", "Breville", "Fellow", "Nespresso"], 115.0),
    ("Vintage & Collectibles/Collectibles/Trading Cards", ["Pokemon", "Wizards", "Funko"], 55.0),
    ("Sports & Outdoors/Outdoors/Camping & Hiking", ["YETI", "Patagonia", "Osprey", "Garmin"], 78.0),
]


def extract_7z(archive_path: Path, dest_dir: Path) -> None:
    """Extract a .7z archive using 7z CLI if present, else Python py7zr."""
    seven_zip = shutil.which("7z")
    if seven_zip:
        subprocess.run(
            [seven_zip, "e", str(archive_path), f"-o{dest_dir}", "-y"],
            check=True,
        )
        return
    try:
        import py7zr  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "7z CLI not found and py7zr is not installed. Run: python -m pip install py7zr"
        ) from exc
    with py7zr.SevenZipFile(archive_path, mode="r") as archive:
        archive.extractall(path=dest_dir)


def try_root_dataset() -> bool:
    """Locate train.tsv or train.tsv.7z in repository root."""
    root_tsv = REPO_ROOT / "train.tsv"
    if root_tsv.exists() and root_tsv.stat().st_size > 0:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        shutil.move(str(root_tsv), str(TARGET_TSV))
        SOURCE_MARKER.write_text("mercari-kaggle", encoding="utf-8")
        print(f"Moved {root_tsv} -> {TARGET_TSV}")
        return True

    root_7z = REPO_ROOT / "train.tsv.7z"
    if root_7z.exists() and root_7z.stat().st_size > 0:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        extract_7z(root_7z, DATA_DIR)
        if TARGET_TSV.exists():
            SOURCE_MARKER.write_text("mercari-kaggle", encoding="utf-8")
            print(f"Extracted {root_7z} -> {TARGET_TSV}")
            return True
    return False


def try_kaggle_download() -> bool:
    """Download Mercari dataset via Kaggle CLI if credentials exist."""
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    has_env = bool(os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))
    kaggle_cli = shutil.which("kaggle")
    if not kaggle_cli or (not kaggle_json.exists() and not has_env):
        return False

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                kaggle_cli,
                "competitions",
                "download",
                "-c",
                "mercari-price-suggestion-challenge",
                "-f",
                "train.tsv.7z",
                "-p",
                str(DATA_DIR),
            ],
            check=True,
        )
        archive = DATA_DIR / "train.tsv.7z"
        if archive.exists():
            extract_7z(archive, DATA_DIR)
            archive.unlink(missing_ok=True)
        if TARGET_TSV.exists():
            SOURCE_MARKER.write_text("mercari-kaggle", encoding="utf-8")
            print(f"Downloaded Mercari dataset -> {TARGET_TSV}")
            return True
    except Exception as exc:
        print(f"Kaggle download failed ({exc}); continuing to fallback.")
    return False


def generate_synthetic_dataset(rows: int = 50_000, seed: int = 42) -> None:
    """Generate a realistic synthetic dataset so builds succeed without Kaggle access."""
    rng = random.Random(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    adjectives = ["Mint", "Clean", "Authentic", "Bundle", "Limited", "Lightly Used", "Sealed"]
    with TARGET_TSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(
            [
                "train_id",
                "name",
                "item_condition_id",
                "category_name",
                "brand_name",
                "price",
                "shipping",
                "item_description",
            ]
        )
        for idx in range(rows):
            cat, brands, base_price = rng.choice(SYNTHETIC_CATEGORIES)
            brand = rng.choice(brands) if rng.random() > 0.15 else ""
            cond = rng.choices([1, 2, 3, 4, 5], weights=[43, 25, 29, 2, 1])[0]
            ship = 1 if rng.random() > 0.45 else 0
            adj = rng.choice(adjectives)
            cond_mult = {1: 1.25, 2: 1.05, 3: 0.85, 4: 0.65, 5: 0.45}[cond]
            ship_bonus = 4.0 if ship else 0.0
            noise = rng.uniform(0.75, 1.30)
            price = round(max(3.0, base_price * cond_mult * noise + ship_bonus), 1)
            leaf = cat.split("/")[-1]
            title = f"{adj} {brand or 'Classic'} {leaf}".strip()
            desc = (
                f"{adj} condition {leaf.lower()} from {brand or 'unbranded'} "
                f"stored in smoke-free home. {'Free shipping included.' if ship else 'Buyer pays shipping.'}"
            )
            writer.writerow([idx, title, cond, cat, brand, price, ship, desc])
    SOURCE_MARKER.write_text("synthetic data", encoding="utf-8")
    print(f"Generated {rows} synthetic rows -> {TARGET_TSV}")


def ensure_dataset() -> str:
    """Ensure ml/data/train.tsv exists and return its data_source label."""
    if TARGET_TSV.exists() and TARGET_TSV.stat().st_size > 0:
        if SOURCE_MARKER.exists():
            return SOURCE_MARKER.read_text(encoding="utf-8").strip()
        # Existing large Mercari file (>50MB) is the real Kaggle dataset
        source = "mercari-kaggle" if TARGET_TSV.stat().st_size > 50_000_000 else "synthetic data"
        SOURCE_MARKER.write_text(source, encoding="utf-8")
        return source

    if try_root_dataset():
        return "mercari-kaggle"
    if try_kaggle_download():
        return "mercari-kaggle"

    generate_synthetic_dataset()
    return "synthetic data"


if __name__ == "__main__":
    src = ensure_dataset()
    print(f"Dataset ready at {TARGET_TSV} (data_source={src})")
    sys.exit(0)
