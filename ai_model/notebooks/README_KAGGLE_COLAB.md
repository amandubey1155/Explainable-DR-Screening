# Training on Kaggle Notebooks (Recommended Free GPU Guide)

Because **APTOS 2019 Blindness Detection** is hosted directly on Kaggle, training on Kaggle avoids downloading ~9.5 GB of competition files to your laptop and gives you a free NVIDIA GPU.

## Step-by-Step Instructions
1. Push your `Explainable-DR-Screening` repository to GitHub (remember: `.gitignore` keeps `.env` and `storage/` private).
2. Create a new **Kaggle Notebook**:
   - **Settings → Accelerator → GPU T4 x2 (or P100)**
   - **Settings → Internet → On** (needed to download ImageNet weights for EfficientNetB0/ResNet50)
   - **Add Input → Competitions → `aptos2019-blindness-detection`**
3. Clone your repo inside the Kaggle notebook and run EDA + splitting:
   ```bash
   !git clone <YOUR_GITHUB_REPO_URL>
   %cd Explainable-DR-Screening
   !python -m ai_model.dataset.eda_and_split
   ```
   This reads `/kaggle/input/aptos2019-blindness-detection` and writes leakage-free splits to `/kaggle/working/splits/`.
4. Train Baseline CNN (fast sanity check) and EfficientNetB0 (main model):
   ```bash
   !python -m ai_model.training.train_pipeline --splits-dir /kaggle/working/splits --output-dir /kaggle/working/saved_models --arch baseline_cnn --epochs-stage1 8
   !python -m ai_model.training.train_pipeline --splits-dir /kaggle/working/splits --output-dir /kaggle/working/saved_models --arch efficientnetb0 --epochs-stage1 8 --epochs-stage2 10
   ```
   *(Optional comparison)*:
   ```bash
   !python -m ai_model.training.train_pipeline --splits-dir /kaggle/working/splits --output-dir /kaggle/working/saved_models --arch resnet50 --epochs-stage1 8 --epochs-stage2 10
   ```
5. Download `efficientnetb0_dr_v1.keras` and `*_metrics.json` / `*_metadata.json` from `/kaggle/working/saved_models/` and place them inside your laptop's `ai_model/saved_models/` folder!
