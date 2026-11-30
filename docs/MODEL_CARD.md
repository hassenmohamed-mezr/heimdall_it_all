# Model card (research prototype)

**Intended use.** Show a doctor what two research models returned, next to the inputs. **Not** for diagnosis, triage, screening decisions or patient care.

## Mammography score
- Output: a calibrated 0-1 score plus a decision against a chosen threshold, and a Grad-CAM box.
- Held-out performance as recorded in the mammography repo: weighted ROC-AUC about **0.77**. At the `balanced` threshold: sensitivity about 69%, specificity about 72%, **PPV about 5%** (cancer prevalence is low, so most flagged images are not cancers). Check that repo's README for the exact wording of what was verified on which checkpoint.
- The test split was used once.
- **The box is the region the model attended to (Grad-CAM). It is illustrative, not a verified lesion location, and it has not been validated.**
- Needs a reasonable full-field mammogram (DICOM/PNG/JPG). Without the YOLOX ROI step it falls back to a simple crop and is less reliable.

## Clinical risk
- Output: the 1-year probability from four calibrated models and their weighted average. Inputs: 11 fields (age, BMI, parity, menopause, HRT, first-degree relatives, breast density, prior procedure, last mammogram result).
- Trained on BCSC data; see that repo for subgroup and calibration results. Not a lifetime-risk tool.

## The chat assistant
- Reports the tools' results in three parts (Result / Evidence / Limits) in the doctor's language, using only numbers the tools returned.
- "No opinions" is enforced by the system prompt only. It is not a filter and can fail; do not rely on it as a safety control.

## Known limits
No clinical validation; single-dataset training; no fairness audit across sites or devices; no authentication, quotas or persistence; Groq is an external service (the chat text, not the images, leaves the machine; the LLM never receives the image).
