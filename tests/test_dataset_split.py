from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from ai_model.dataset.eda_and_split import (
    compute_dhash,
    compute_training_class_weights,
    inspect_images,
    make_leakage_free_splits,
)


def _write_dummy_image(path: Path, seed: int) -> None:
    rng = np.random.default_rng(seed)
    img = rng.integers(0, 255, size=(64, 64, 3), dtype=np.uint8)
    cv2.imwrite(str(path), img)


def test_leakage_free_splits_keep_duplicate_groups_together(tmp_path: Path):
    images_dir = tmp_path / "train_images"
    images_dir.mkdir(parents=True)

    rows = []
    # Create 30 synthetic images across 5 classes, including 2 identical pairs
    for i in range(30):
        id_code = f"sample_{i:03d}"
        seed = 999 if i in (0, 1) else (888 if i in (2, 3) else i)
        _write_dummy_image(images_dir / f"{id_code}.png", seed=seed)
        rows.append({"id_code": id_code, "diagnosis": i % 5})

    df = pd.DataFrame(rows)
    clean_df, corrupt = inspect_images(df, images_dir)

    assert corrupt == []
    assert len(clean_df) == 30
    # Identical pairs must produce identical dHash
    assert clean_df.loc[clean_df["id_code"] == "sample_000", "dhash"].iloc[0] == (
        clean_df.loc[clean_df["id_code"] == "sample_001", "dhash"].iloc[0]
    )

    train_df, val_df, test_df = make_leakage_free_splits(clean_df)
    assert len(train_df) + len(val_df) + len(test_df) == 30

    # No group_id should appear in more than one split
    assert set(train_df["group_id"]).isdisjoint(set(val_df["group_id"]))
    assert set(train_df["group_id"]).isdisjoint(set(test_df["group_id"]))
    assert set(val_df["group_id"]).isdisjoint(set(test_df["group_id"]))

    weights = compute_training_class_weights(train_df)
    assert set(weights.keys()).issubset({0, 1, 2, 3, 4})


def test_dhash_is_deterministic():
    img = np.zeros((64, 64, 3), dtype=np.uint8)
    img[:, 32:] = 255
    assert compute_dhash(img) == compute_dhash(img)
