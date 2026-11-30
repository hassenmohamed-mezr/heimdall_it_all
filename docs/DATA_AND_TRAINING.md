# Data and training

## Mammography model (`components/mammography`)

**Data.** RSNA Screening Mammography Breast Cancer Detection (Kaggle competition `rsna-breast-cancer-detection`): DICOM screening mammograms with a per-breast cancer label. Not redistributable: accept the competition rules and download it yourself.

**Preparation.** Each full image is cropped to the breast with the YOLOX ROI detector (dangnh0611), saved as PNG ROI crops (the manifest records the detector box, confidence and the original size), and split **by patient** (verified: no patient appears in two splits) into train / val / test. The manifest lists 11,938 ROI images: 4,878 train (805 positive), 3,537 val (177 positive), 3,523 test (176 positive), before the flagged images below are removed. Images flagged `too_dark` or `mostly_background` are dropped from training. The ROI crops used for training were stored in the maintainer's Kaggle dataset `marwanmezr/rsna-bcmm` (`roi_out/`); that dataset is derived from competition data, so treat it as private to the competition terms.

**Records** (in the mammography repo, mirrored by `provenance/README.md`):
- `Output/EDA/eda/manifest.csv` - one row per image: `image_id, patient_id, split, cancer, eval_weight, flags, ...` (this is the split list).
- `Output/EDA/eda/eda_report.json` - integrity, split and intensity statistics.
- `Output/training/phase1`, `Output/training/final` - configs, per-epoch histories, and `final.json` (which phase was chosen).

**Training.** ConvNeXt-Tiny (ImageNet-pretrained via `timm`), input 1024x640 with the chest wall on the left, two phases; phase 2 was selected (validation weighted ROC-AUC 0.7856 vs 0.7687 for phase 1). Class imbalance handled with a balanced sampler (`loader.balance: sampler`). AdamW (no weight decay on biases/norms); settings in `Output/training/final/config.yaml` (lr 2e-5, weight decay 0.1, drop-path 0.25, AMP, batch 8 x 2 accumulation, seed 42). Trained on one NVIDIA T4 on Kaggle. Validation: 3,505 images, 174 positive.

**Calibration and thresholds.** A Platt scaling fitted on the validation split (a=0.3938, b=-3.4535) maps the logit to a 0-1 score. Three operating thresholds are stored in the bundle: `high_sensitivity` 0.00813, `balanced` 0.014377 (default), `high_specificity` 0.05426. The test split was used once; see `docs/MODEL_CARD.md` for the numbers and their limits.

**Weights.** `himdal_mammo_bundle.pt` = ConvNeXt weights + preprocessing settings + calibration + thresholds. It can be rebuilt with `notebooks/05_package_and_predict.ipynb` in the mammography repo.

## Clinical-risk model (`components/clinical`)

**Data.** BCSC Risk Estimation Dataset (https://www.bcsc-research.org/index.php/datasets/rfdataset). Download it from BCSC (their terms apply) and keep the raw `risk.csv` out of git (already ignored). Derived splits live in the repo under `data/04_splits/`; documentation under `docs/dataset/` and `docs/DATA_DOCUMENTATION.md`.

**Models.** Logistic regression, gradient boosting, MLP and random forest, each calibrated (sigmoid), averaged with weights into `weighted_average`: a 1-year probability of breast cancer after a screening mammogram. Trained models and encoders are in the repo (`models/`). Details: `docs/MODELS.md`, `docs/EXPERIMENTS_AND_RESULTS.md`, `docs/INFERENCE.md`. Pinned: scikit-learn 1.9.1, numpy 2.5.4, pandas 3.1.0, joblib 1.6.0.

## Reproducing
- Clinical: `docs` in that repo (`python -m src.data.load_splits`, `python -m src.preprocessing.fit_preprocessing`, `python -m src.training.cv --with-train`).
- Mammography: notebooks `03_train`, `04_evaluate`, `05_package_and_predict` (Kaggle T4); training code is in `src/train.py`, `src/evaluate.py`.
