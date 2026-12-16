# Architecture

```
browser (components/ui, served by the backend at /)
   │  POST /api/chat  (multipart: sessionId, message, clinical JSON, image file, language)
   ▼
backend :8000  ── Groq (tool calling) ──► decides which tool(s) to call
   │                                     (a submitted form/image forces the first call)
   ├─ POST :8001/api/risk/predict   (clinical)      JSON in, weighted_average out (logistic regression + gradient boosting)
   └─ POST :8002/api/mammo/analyze  (mammography)   file in, probability/decision/box/preview out
```

Rules enforced in code: form values are passed verbatim (the LLM cannot change them); the LLM never sees images or base64; each tool runs at most once per turn; if Groq fails the tool cards are still returned with an `error` field.

**State.** The latest findings of each patient are written to `components/backend/data/patients.json` after every turn and read back at start; conversations stay in memory, images are not kept. `DELETE /api/patients/{id}` removes a patient from both. Names and chats are in the browser only.

**Login.** Optional, one shared account: `HIMDAL_AUTH_USER` and a bcrypt `HIMDAL_AUTH_HASH` in `.env`. When set, the app and its API need the sign-in page, and repeated wrong passwords lock it for a while. `share.bat` refuses to open a public link without it.

**Why three virtualenvs.** The clinical and mammography repos both have a top-level `src` package and pin different libraries, so each runs in its own process and environment; the backend talks to them over HTTP. The launcher manages all three.

**Config.** One root `.env` (read by the backend via `HIMDAL_ENV_FILE`); ports and the mammography device are set there. Paths to the weights are passed to the mammography service through `HIMDAL_BUNDLE`, `HIMDAL_YOLOX`, `HIMDAL_WINNER`.
