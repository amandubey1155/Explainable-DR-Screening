# Model Evaluation Metrics Explained

Because DR datasets are **imbalanced** (Class `0: No DR` dominates while Classes `3` and `4` are minority classes), **accuracy alone is misleading**. [`metrics.py`](../ai_model/evaluation/metrics.py) evaluates all models on the untouched Test split using:

- **Accuracy:** Overall fraction of correct predictions (`(TP + TN) / Total`).
- **Precision:** Out of images predicted as Class $k$, how many truly belong to Class $k$ (`TP / (TP + FP)`).
- **Recall (Sensitivity):** Out of all *actual* Class $k$ cases, how many did the model catch (`TP / (TP + FN)`)? Crucial so severe/proliferative cases are not missed.
- **Specificity:** Out of all *non*-Class $k$ cases, how many were correctly excluded (`TN / (TN + FP)`)? Reduces false alarms.
- **F1-Score:** Harmonic mean of Precision and Recall (`2 * P * R / (P + R)`).
- **Macro Average vs. Weighted Average:**
  - *Macro avg* treats all 5 classes equally (reveals if rare Classes 3 & 4 fail!).
  - *Weighted avg* weights by class frequency.
- **Confusion Matrix:** `5×5` table showing exact true vs. predicted counts (and whether mistakes are near misses like `2→3` vs dangerous misses like `4→0`).
- **ROC-AUC (One-vs-Rest):** Measures probability ranking quality across thresholds (`0.5` = random guessing, `1.0` = perfect separation).

*Experimental Results: Pending Kaggle GPU training run on APTOS 2019. No simulated or fabricated scores are recorded here.*
