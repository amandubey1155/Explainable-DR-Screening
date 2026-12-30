# Model Training Workflow

## Training Environment Decision
- Local machine runs Windows + Python 3.13 (`TensorFlow 2.22.1` CPU). Because TensorFlow ≥ 2.11 dropped native Windows GPU support, training is executed on **Kaggle Notebooks / Google Colab (T4 GPU)** using [`train_pipeline.py`](../ai_model/training/train_pipeline.py).
- Trained `.keras` weights and `*_metadata.json` are saved into `ai_model/saved_models/` for FastAPI inference.

## Training Safeguards Implemented
- **Class Weighting:** Computed strictly from `train_split.csv` to penalize misclassifying rare Classes `1`, `3`, and `4`.
- **Training-Only Augmentation:** Flips, mild rotation, zoom, and mild contrast jitter applied via `build_augmentation_block()`.
- **Callbacks:**
  - `ModelCheckpoint`: Saves only the checkpoint with lowest `val_loss`.
  - `EarlyStopping`: Stops training if `val_loss` stops improving (`patience=4`) and restores best weights.
  - `ReduceLROnPlateau`: Halves learning rate when validation loss plateaus.

*Status: Training pipeline implemented and verified via unit tests; full APTOS 2019 Kaggle GPU training run pending.*
