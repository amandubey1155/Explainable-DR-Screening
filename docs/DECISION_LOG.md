# Decision Log

| Date | Decision | Rationale | Alternatives Considered |
| :--- | :--- | :--- | :--- |
| 2026-12-23 | Store images/heatmaps/PDFs on filesystem (`storage/`) and file paths in MySQL | Avoids bloating MySQL with large binary blobs; keeps queries and backups fast | MySQL `LONGBLOB` columns |
| 2026-12-23 | Serve stored images via authenticated FastAPI endpoints | Prevents unauthenticated public access to screening images | Static public `/uploads` folder |
| 2026-12-23 | Use Python 3.13 (`py -3.13`) for `.venv` | Official TensorFlow PyPI wheels support Python 3.13; Python 3.14 is too new for ML wheel stability | Python 3.14 |
| 2026-12-24 | Use `pwdlib[bcrypt]` + `PyJWT` for authentication | Actively maintained and compatible with Python 3.13 (avoids legacy `passlib`/`crypt` issues) | `passlib[bcrypt]` |
| 2026-12-24 | Share preprocessing logic between `ai_model/` and `backend/` | Prevents training-serving skew where training and API preprocess images differently | Separate duplicate preprocessing code |
| 2026-12-25 | Train heavy CNN models on Kaggle/Google Colab T4 GPU | TensorFlow >= 2.11 dropped native Windows GPU support; Kaggle provides free GPU and direct APTOS 2019 access | Setting up WSL2 CUDA locally |
| 2026-12-25 | Group APTOS 2019 splits by perceptual `dHash` using `StratifiedGroupKFold` | APTOS 2019 lacks patient IDs; grouping by `dHash` prevents near-duplicate images from leaking across splits | Naive random `train_test_split` |
