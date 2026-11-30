# Provenance - where the evidence lives

Small records stay inside the component repositories (pinned by the submodules), so nothing is duplicated here.

| Evidence | Path |
|---|---|
| Mammography split list (image_id, patient_id, split, label) | `components/mammography/Output/EDA/eda/manifest.csv` |
| Data integrity / split / intensity statistics | `components/mammography/Output/EDA/eda/eda_report.json` |
| Training configs and per-epoch histories | `components/mammography/Output/training/` |
| Selected phase and validation AUCs | `components/mammography/Output/training/final/final.json` |
| Thresholds, calibration (Platt a, b) | inside `assets/mammography/himdal_mammo_bundle.pt` (keys `thresholds` and `calibration`) |
| Clinical splits | `components/clinical/data/04_splits/` |
| Clinical experiments and model metadata | `components/clinical/docs/EXPERIMENTS_AND_RESULTS.md`, `components/clinical/docs/MODELS.md`, `components/clinical/models/` |
| Sample patient for the smoke test | `provenance/sample_patient.json` |
| Clinical baseline on the maintainer's machine | `provenance/expected_clinical.json` (create with `python scripts/smoke_test.py --record`) |

Raw RSNA images and the raw BCSC file are not stored anywhere in this project; see `docs/DATA_AND_TRAINING.md`.
