---
name: sdr-template-demo-review
description: Verify the observable claims in the SDR phone-agent template demo. Use when reviewing the 60.5 s browser-studio recording, its captions, or the case-study SPEC. It checks the source hash, caption integrity, the booking-boundary phrases and the interruption note; it does not turn the demo into a benchmark.
license: MIT
---

# SDR template demo review

A small review skill for the case-study source: the SDR phone-agent template's
actual browser studio with a synthetic prospect.

## Inputs

- `media/studio-demo.mp4` — source video; expected SHA-256
  `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`.
- `media/studio-demo.vtt` — 14 captions, no overlaps.
- `media/studio-demo-transcript.txt` — speaker-labelled transcript and method.
- `SPEC.md` — the single-source spec and its limits.
- `notes/reader-a.md` — the reader pass.
- `notes/reader-b-unavailable.md` — the failed Gemini attempt.
- `notes/coverage.json` — 1 fps + transcript coverage, no gaps.
- `notes/frames.json` and `notes/frames/` — 1 fps frame evidence.
- `notes/contact.jpg` — 5×13 contact sheet.
- `notes/path-map.md` — repo-to-bundle path mapping.
- `notes/source.md` — source provenance and hash.

Prerequisites: `bash`, `python3`, and either `sha256sum` or `shasum`. The media is
included; the check does not need the network.

## Steps

1. Verify the source hash. If it differs, stop; the review is for this file only.
2. Parse the VTT: 14 cues, positive durations, no overlaps.
3. Check the transcript includes both boundary moments:
   - the 23.5 s booking request;
   - the 49.5 s refusal, “I can't book meetings in this demo environment.”
4. Check the 26.0 s note: the prospect interrupts the booking turn; the agent
   does not complete an answer to the 23.5 s request. Do not call this a barge-in
   over audible agent speech unless the audio shows it.
5. Confirm the SPEC keeps `SINGLE SOURCE` labels and records that Reader B was
   attempted but returned no sample.

## Check

```sh
./check.sh
```

The script exits non-zero on a changed source, a broken caption file, a missing
boundary phrase, a frame hash mismatch, or a missing provenance note.

## What this does not prove

- It is not a latency benchmark; the audio tracks were mixed with a 1.5 s offset.
- It does not prove a booking, CRM write, telephony integration or customer call.
- It does not prove the UI state labels are frame-accurate; they lag the audio.
- It does not prove how a real customer would behave or how providers retain audio.

## Provenance

`SPEC.md`, `notes/`, `notes/coverage.json`, `notes/source.md` and the included
media travel with the review. The case study is a single-reader run; the Gemini
failure is recorded, not hidden.
