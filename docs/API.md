# API (backend)

`POST /api/chat` - multipart form: `sessionId`, `message`, `language` (`ar`|`en`), optional `clinical` (JSON, 11 fields), optional `image` (.dcm/.png/.jpg).
Response: `{sessionId, text, results:[{tool:"clinical_risk"|"mammography", status, data}], language, error?}`.

`DELETE /api/patients/{id}` - forget one patient: her results, the conversation and the saved copy.

`POST /api/demo` loads the demo day (nine made-up patients with recorded results) and returns them; `DELETE /api/demo` removes them.

With the login switched on, every `/api/` call above needs it.

`GET /api/health` - backend status, whether the key is set and where it came from, tool reachability.

Tool services (internal): `POST :8001/api/risk/predict` (JSON), `POST :8002/api/mammo/analyze` (multipart `file`, optional `decision`), both with `GET /api/health`. Field lists and error codes: see each component's README.

Python entry points: `SUPMT.predict_patient(dict)` (clinical) and `src.infer.predict_mammogram(image, decision=None, return_images=False)` (mammography).
