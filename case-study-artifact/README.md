# SDR template demo review — artifact notes

This directory is the self-contained review artifact.

- `media/studio-demo.mp4` — source video, 60.5 s.
- `media/studio-demo.vtt` — 14 captions, no overlaps.
- `media/studio-demo-transcript.txt` — speaker-labelled transcript and method.
- `SPEC.md` — the single-source spec and limits.
- `notes/reader-a.md` — local frame/caption reading.
- `notes/reader-b-unavailable.md` — the failed Gemini attempt.
- `notes/coverage.json` — 1 fps + transcript coverage, no gaps.
- `notes/frames.json` — manifest of 61 frames.
- `notes/frames.sha256` — per-frame hashes.
- `notes/frames/` — the 61 one-fps frames.
- `notes/contact.jpg` — 5×13 contact sheet.
- `notes/contact.sha256` — contact-sheet hash.
- `notes/frame-ocr.json` — OCR of six key frames.
- `notes/transcript-segments.json` — 14 timed caption segments.
- `notes/source-check.md` — direct frame/caption source check.
- `notes/reader-a.md` — the reader pass.
- `notes/reader-b-unavailable.md` — the failed Gemini attempt.
- `notes/path-map.md` — repo-to-bundle path mapping.
- `notes/manifest.txt` — full artifact file manifest with sizes/hashes.
- `notes/source.md` — source provenance and hash.
- `check.sh` — verifies the hash, captions, coverage, all frames, labels and phrases.

Run `./check.sh` from this directory. Prerequisites: `bash`, `python3`, and
either `sha256sum` or `shasum`. The media is included; no network is needed.
