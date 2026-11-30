# Troubleshooting

- **The page shows the same demo numbers every time** - the UI repo still has `USE_MOCK = true` in `js/api.js`. Set it to `false` (and `API_BASE_URL = ''`), push, update the submodule. `scripts/doctor.py` flags this.
- **Chat says the language service is unavailable** - check `GROQ_API_KEY` in `.env` and that `GROQ_MODEL` is available to your account (`GET https://api.groq.com/openai/v1/models`). `/api/health` shows where the key was read from. A burst of 429s on the free tier is retried automatically.
- **Mammography runs on CPU / is slow** - the pinned PyTorch needs a driver that supports CUDA 13.x (`nvidia-smi` shows "CUDA Version"). Update the driver or accept CPU.
- **Clinical numbers differ from the recorded baseline** - library versions. The clinical models were fitted with scikit-learn 1.9.1, numpy 2.5.4, pandas 3.1.0, joblib 1.6.0; run `.venvs\clinical\Scripts\python -m pip list`. Then run `scripts/smoke_test.py`.
- **`pycocotools` fails to build on Windows** - install the Microsoft C++ Build Tools, or `pip install pycocotools-windows` in `.venvs/mammography`.
- **Port already in use** - `python scripts/launch.py --stop`, or change `HIMDAL_PORT_*` in `.env`.
- **Weights not found / checksum mismatch** - delete the file in `assets/` and start again, or put it in `assets/_manual/`.
- Service logs: `logs/*.log`.
