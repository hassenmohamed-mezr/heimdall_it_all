# API (backend)

`POST /api/chat` - multipart form: `sessionId`, `message`, `language` (`ar`|`en`), optional `clinical` (JSON, 11 fields), optional `image` (.dcm/.png/.jpg).
Response: `{sessionId, text, results:[{tool:"clinical_risk"|"mammography", status, data}], language, error?}`.

`GET /api/health` - backend status, whether the key is set and where it came from, tool reachability.

Tool services (internal): `POST :8001/api/risk/predict` (JSON), `POST :8002/api/mammo/analyze` (multipart `file`, optional `decision`), both with `GET /api/health`. Field lists and error codes: see each component's README.

Python entry points: `SUPMT.predict_patient(dict)` (clinical) and `src.infer.predict_mammogram(image, decision=None, return_images=False)` (mammography).
