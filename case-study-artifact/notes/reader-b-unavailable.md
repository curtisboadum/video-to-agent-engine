# Reader B unavailable (2026-12-08)

The Gemini reader was attempted on the local source video. No sample was
returned, so the case-study spec is **SINGLE SOURCE** (Reader A only).

## Observed

- `GET https://generativelanguage.googleapis.com/v1/models` with the configured
  key returned a model list, so authentication works.
- `POST .../v1beta/models/gemini-2.5-flash:generateContent` returned HTTP 404:
  “This model models/gemini-2.5-flash is no longer available to new users.”
- `POST .../v1/models/gemini-3.5-flash:generateContent`,
  `.../v1/models/gemini-3.5-flash-lite:generateContent` and
  `.../v1/models/gemini-2.5-flash-lite:generateContent` also returned HTTP 404
  with an empty body for this key.
- The `google-genai==1.47.0` client produced no text within 180 s and was
  terminated.

## Meaning

- Reader B is not available for this run. The case study uses Reader A alone.
- No media was uploaded to Gemini. No paid model was called. No model was
  substituted for Reader B.
- This is provider availability, not a privacy decision. The case study keeps
  every SPEC line at SINGLE SOURCE or SOURCE CHECK and records the failure rather
  than guessing.
