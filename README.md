# HIMDAL (heimdall)

A research prototype of a **doctor-facing breast-cancer decision-support system**. A doctor fills a clinical form and/or uploads a mammogram, and a chat assistant reports what two models returned, in Arabic or English. It never gives a diagnosis, an opinion or a recommendation: the treating physician decides.

> **Research use only. Not a medical device. Not validated clinically.** Use synthetic or fully de-identified data only: there are no logins, no quotas and no encryption yet, and chat sessions live in memory.

## Run it (Windows)

1. Install **Python 3.14 or 3.15** (3.11+ may work) and **git**.
2. `git clone --recurse-submodules https://github.com/hassenmohamed-mezr/heimdall.git`
3. Double-click **`start.bat`**. First run: it installs three isolated environments (~8-10 GB, mostly PyTorch), downloads the weights, asks once for your free [Groq key](https://console.groq.com/keys), starts everything and opens `http://127.0.0.1:8000`.

Linux/macOS: `./start.sh`. Stop with Ctrl+C in the window, or `stop.bat`.

| Command | What it does |
|---|---|
| `start.bat --mock` | UI + chat only, with canned tool results. No models, no GPU, no weights. Good for a first look. |
| `start.bat --lan` | Also reachable from your phone on the same Wi-Fi; opens port 8000 to your network, so use trusted networks and synthetic data only. |
| `start.bat --cpu` | Force CPU for the mammography model (slow but works anywhere). |
| `python scripts/doctor.py` | Tells you what is missing (Python, git, driver, weights, ports, UI mock flag). |
| `python scripts/smoke_test.py` | Checks the running system; `--image FILE` also tests the mammography model. |
| `python scripts/launch.py --status` | Which services answer. |

## Phone access

1. Once, open PowerShell **as Administrator** and run:
   `New-NetFirewallRule -DisplayName "HIMDAL 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private`
2. In PowerShell, run `.\start.bat --lan` (type the `.\` prefix).
3. Open the printed address on your phone on the same Wi-Fi. The PC must stay on and awake, and the Windows network must be set to **Private**.

GPU mode needs an NVIDIA driver that supports CUDA 13.x (the pinned PyTorch is `+cu130`). Otherwise the launcher uses CPU and says so.

## What is inside

```
 browser ──► backend :8000 (FastAPI + Groq tool calling; also serves the UI)
                 ├──► clinical service    :8001  4 models averaged -> 1-year risk
                 └──► mammography service :8002  YOLOX ROI -> ConvNeXt-Tiny -> calibrated score + Grad-CAM box
```

| Folder | Repository | Role |
|---|---|---|
| `components/ui` | [Heimdall_UI](https://github.com/hassenmohamed-mezr/Heimdall_UI) | Chat interface |
| `components/backend` | [himdal-backend](https://github.com/hassenmohamed-mezr/himdal-backend) | Agent, system prompt, tool routing |
| `components/clinical` | [bcsc-clinical-risk-research](https://github.com/hassenmohamed-mezr/bcsc-clinical-risk-research) | BCSC-based 1-year risk models |
| `components/mammography` | [mammogram-cancer-classifier](https://github.com/hassenmohamed-mezr/mammogram-cancer-classifier) | Mammogram classifier |

The components are git submodules pinned to the commits that were tested together.

## Weights, data and training records

- **Weights** (not in git, downloaded by the launcher into `assets/` and checked with SHA-256): see [`assets.json`](assets.json) and the public Kaggle dataset listed there.
- **Training data and how the models were trained:** [`docs/DATA_AND_TRAINING.md`](docs/DATA_AND_TRAINING.md). The raw data (RSNA mammograms, BCSC risk file) is **not** redistributed; the document says where to get it.
- **Records** (configs, histories, thresholds, split manifest): [`provenance/`](provenance/README.md).
- **What the models can and cannot do:** [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md).

## Credits - please read

- **The YOLOX ROI detector (`yolox_nano_416_roi_torch.pth`) and its source code belong to [dangnh0611](https://github.com/dangnh0611/kaggle_rsna_breast_cancer)** (RSNA 2022 Screening Mammography Breast Cancer Detection, winning solution; MIT licence). They are **not** this project's work and are not covered by this repository's licence. They are mirrored in the Kaggle dataset only so the demo can run; the original author's licence and terms apply.
- The ConvNeXt-Tiny classifier, its calibration and thresholds, the clinical models, the backend and the UI are this project's work.
- Datasets: RSNA Screening Mammography Breast Cancer Detection (Kaggle competition) and the Breast Cancer Surveillance Consortium (BCSC) risk-estimation dataset. See [`NOTICE.md`](NOTICE.md).

## Licence

Code in this umbrella repository: Apache-2.0 (see `LICENSE`). Each component keeps its own licence; third-party material keeps its owner's.
