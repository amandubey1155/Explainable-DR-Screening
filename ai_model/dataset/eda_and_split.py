"""
Exploratory Data Analysis (EDA) and Leakage-Free Dataset Splitting for APTOS 2019.

Works both locally (ai_model/dataset/raw) and on Kaggle (/kaggle/input/aptos2019-blindness-detection).
Key safeguards:
1. Verifies every image can actually be opened (flags corrupted files).
2. Computes exact MD5 + perceptual dHash to group exact/near-duplicate images.
3. Splits into Train (70%), Validation (15%), and Test (15%) using StratifiedGroupKFold
   so class balance is preserved AND duplicate groups never span across splits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.utils.class_weight import compute_class_weight

DR_CLASS_NAMES = {
    0: "No DR",
    1: "Mild",
    2: "Moderate",
    3: "Severe",
    4: "Proliferative DR",
}


def find_image_path(images_dir: Path, id_code: str) -> Path | None:
    """Locate an image file for a given id_code across common image extensions."""
    for ext in (".png", ".jpg", ".jpeg"):
        candidate = images_dir / f"{id_code}{ext}"
        if candidate.exists():
            return candidate
    return None


def compute_md5(file_path: Path) -> str:
    """Compute exact MD5 hash of a file to catch byte-identical duplicates."""
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_dhash(image_bgr: np.ndarray, hash_size: int = 8) -> str:
    """
    Compute perceptual difference hash (dHash).

    Resizes to (hash_size + 1, hash_size) grayscale and compares adjacent horizontal pixels.
    Two near-identical images (even re-saved at slightly different compression) produce
    the same or nearly identical dHash.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = "".join("1" if val else "0" for val in diff.flatten())
    return f"{int(bits, 2):016x}"


def inspect_images(df: pd.DataFrame, images_dir: Path) -> tuple[pd.DataFrame, list[str]]:
    """Verify image readability, extract dimensions, and compute duplicate group IDs."""
    records = []
    corrupt_or_missing = []

    for row in df.itertuples(index=False):
        id_code = str(row.id_code)
        diagnosis = int(row.diagnosis)
        img_path = find_image_path(images_dir, id_code)

        if img_path is None:
            corrupt_or_missing.append(f"{id_code}: file missing")
            continue

        img = cv2.imread(str(img_path))
        if img is None or img.size == 0:
            corrupt_or_missing.append(f"{id_code}: unreadable or empty image")
            continue

        height, width, channels = img.shape
        records.append(
            {
                "id_code": id_code,
                "diagnosis": diagnosis,
                "class_name": DR_CLASS_NAMES.get(diagnosis, "Unknown"),
                "image_path": str(img_path),
                "width": int(width),
                "height": int(height),
                "channels": int(channels),
                "aspect_ratio": round(width / max(height, 1), 3),
                "md5": compute_md5(img_path),
                "dhash": compute_dhash(img),
            }
        )

    clean_df = pd.DataFrame(records)
    if not clean_df.empty:
        # Group by dHash so exact/near-duplicate images stay in the same split
        clean_df["group_id"] = clean_df["dhash"]
    return clean_df, corrupt_or_missing


def make_leakage_free_splits(
    df: pd.DataFrame,
    group_col: str = "group_id",
    target_col: str = "diagnosis",
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Split dataset into ~70% train, ~15% validation, ~15% test without group leakage.

    Uses StratifiedGroupKFold (6 folds -> 1 fold ~16.7% test, then 5 folds on remaining
    ~83.3% -> 1 fold ~16.7% of total for val, leaving ~66.7-70% train).
    """
    if len(df) < 10:
        raise ValueError("Dataset too small to split into train/val/test.")

    # Step 1: Hold out ~15% (1 of 6 folds) as the untouched Test set
    sgkf_test = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=random_state)
    train_val_idx, test_idx = next(sgkf_test.split(df, df[target_col], df[group_col]))

    train_val_df = df.iloc[train_val_idx].reset_index(drop=True)
    test_df = df.iloc[test_idx].reset_index(drop=True)

    # Step 2: Hold out ~15% of total (~18% of train_val -> 1 of 5 folds) as Validation set
    sgkf_val = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=random_state)
    train_idx, val_idx = next(
        sgkf_val.split(train_val_df, train_val_df[target_col], train_val_df[group_col])
    )

    train_df = train_val_df.iloc[train_idx].reset_index(drop=True)
    val_df = train_val_df.iloc[val_idx].reset_index(drop=True)

    # Sanity assertions: zero group overlap across splits
    train_groups = set(train_df[group_col])
    val_groups = set(val_df[group_col])
    test_groups = set(test_df[group_col])
    assert train_groups.isdisjoint(val_groups), "Data leakage detected between train and val!"
    assert train_groups.isdisjoint(test_groups), "Data leakage detected between train and test!"
    assert val_groups.isdisjoint(test_groups), "Data leakage detected between val and test!"

    return train_df, val_df, test_df


def compute_training_class_weights(train_df: pd.DataFrame) -> dict[int, float]:
    """Compute balanced class weights from TRAINING labels only."""
    classes = np.sort(train_df["diagnosis"].unique())
    weights = compute_class_weight(
        class_weight="balanced",
        classes=classes,
        y=train_df["diagnosis"].to_numpy(),
    )
    return {int(cls): round(float(w), 4) for cls, w in zip(classes, weights)}


def save_eda_plots(df: pd.DataFrame, output_dir: Path) -> None:
    """Save class distribution and resolution scatter plots for documentation."""
    output_dir.mkdir(parents=True, exist_ok=True)

    counts = df["diagnosis"].value_counts().sort_index()
    labels = [f"{k}: {DR_CLASS_NAMES.get(k, k)}" for k in counts.index]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(labels, counts.values, color=["#10b981", "#84cc16", "#f59e0b", "#f97316", "#ef4444"])
    ax.set_title("APTOS 2019 Diabetic Retinopathy Class Distribution")
    ax.set_ylabel("Number of Images")
    ax.tick_params(axis="x", rotation=15)
    for bar, count in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, count + 15, str(count), ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(output_dir / "class_distribution.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.scatter(df["width"], df["height"], alpha=0.4, s=15, color="#0284c7")
    ax.set_title("Image Resolution Distribution (Width vs Height)")
    ax.set_xlabel("Width (px)")
    ax.set_ylabel("Height (px)")
    fig.tight_layout()
    fig.savefig(output_dir / "image_resolutions.png", dpi=150)
    plt.close(fig)


def run_eda_and_split(raw_dir: Path, output_dir: Path) -> dict:
    """Run full inspection, duplicate check, stratified group split, and save manifests."""
    csv_path = raw_dir / "train.csv"
    images_dir = raw_dir / "train_images"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Could not find {csv_path}. Download APTOS 2019 into {raw_dir} first."
        )

    raw_df = pd.read_csv(csv_path)
    clean_df, corrupt_list = inspect_images(raw_df, images_dir)

    train_df, val_df, test_df = make_leakage_free_splits(clean_df)
    class_weights = compute_training_class_weights(train_df)

    output_dir.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(output_dir / "train_split.csv", index=False)
    val_df.to_csv(output_dir / "val_split.csv", index=False)
    test_df.to_csv(output_dir / "test_split.csv", index=False)
    save_eda_plots(clean_df, output_dir)

    summary = {
        "total_rows_in_csv": int(len(raw_df)),
        "valid_images": int(len(clean_df)),
        "corrupt_or_missing_count": int(len(corrupt_list)),
        "unique_md5_count": int(clean_df["md5"].nunique()),
        "unique_dhash_groups": int(clean_df["group_id"].nunique()),
        "class_counts": {int(k): int(v) for k, v in clean_df["diagnosis"].value_counts().sort_index().items()},
        "split_sizes": {
            "train": int(len(train_df)),
            "val": int(len(val_df)),
            "test": int(len(test_df)),
        },
        "train_class_weights": class_weights,
        "limitations": [
            "APTOS 2019 train.csv does not include patient IDs; grouping uses perceptual dHash to prevent duplicate/near-duplicate leakage, not patient-level eye-pair grouping."
        ],
    }

    with open(output_dir / "eda_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


def detect_aptos_raw_dir(explicit_dir: Path | None = None) -> Path:
    """Locate APTOS 2019 dataset across local or Kaggle mount paths."""
    if explicit_dir is not None:
        return explicit_dir

    candidates = [
        Path("/kaggle/input/aptos2019-blindness-detection"),
        Path("/kaggle/input/competitions/aptos2019-blindness-detection"),
    ]
    for candidate in candidates:
        if (candidate / "train.csv").exists():
            return candidate

    kaggle_input = Path("/kaggle/input")
    if kaggle_input.exists():
        for csv_match in kaggle_input.rglob("train.csv"):
            if (csv_match.parent / "train_images").exists():
                return csv_match.parent

    return Path("ai_model/dataset/raw/aptos2019")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run EDA and leakage-free splits for APTOS 2019.")
    parser.add_argument("--raw-dir", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()

    raw_dir = detect_aptos_raw_dir(args.raw_dir)
    if args.output_dir is not None:
        out_dir = args.output_dir
    elif Path("/kaggle/working").exists():
        out_dir = Path("/kaggle/working/splits")
    else:
        out_dir = Path("ai_model/dataset/splits")

    print(f"Using raw_dir={raw_dir}, output_dir={out_dir}")
    result = run_eda_and_split(raw_dir=raw_dir, output_dir=out_dir)
    print(json.dumps(result, indent=2))
