# Notice

## Third-party model and code (not this project's work)
- **YOLOX breast ROI detector** (`yolox_nano_416_roi_torch.pth`) and the source repository `kaggle_rsna_breast_cancer` (branch `reproduce`): by **dangnh0611**, from the winning solution of the RSNA 2022 Screening Mammography Breast Cancer Detection competition. Licence: MIT. https://github.com/dangnh0611/kaggle_rsna_breast_cancer
  The checkpoint is made available through the Kaggle dataset in `assets.json` for convenience only; the owner of the work is dangnh0611.
- **ConvNeXt-Tiny** architecture and pretrained initialisation via `timm`; YOLOX architecture via the code above.

## Data (not redistributed here)
- **RSNA Screening Mammography Breast Cancer Detection** - Kaggle competition data, subject to the competition rules. Not redistributable. https://www.kaggle.com/competitions/rsna-breast-cancer-detection
- **BCSC Risk Estimation Dataset** - Breast Cancer Surveillance Consortium. Required acknowledgement: "Data collection and sharing was supported by the National Cancer Institute-funded Breast Cancer Surveillance Consortium (HHSN261201100031C). You can learn more about the BCSC at: http://www.bcsc-research.org/." https://www.bcsc-research.org/

## No medical claim
Outputs are model scores for research. They are not a diagnosis, are not clinically validated, and must not guide patient care.
