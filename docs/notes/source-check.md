# Direct source check — Reader A

This is the manual frame/caption check behind the SOURCE CHECK lines. The
`frame-ocr.json` file is supporting OCR only; Tesseract garbles small text, so
the exact footer/state strings below were read from the frames at full
resolution.

- `frame_t00m00s.jpg`: idle hero; `SDR / voice studio`; `LOCAL DEMO`;
  `A conversation starts here.`
- `frame_t00m05s.jpg`: connected panel; waveform and `Disconnect`; state label.
- `frame_t00m23s.jpg`: `Listening to you` as the 23.5 s booking request begins.
- `frame_t00m26s.jpg`: `Thinking…` as the 26.0 s interruption begins; no agent
  cue between 23.5 and 29.44.
- `frame_t00m49s.jpg`: boundary turn; `frame_t00m50s.jpg`: agent speaking the
  refusal.
- Exact footer, read from the full-resolution frames:
  `Deepgram Nova-3 · GPT-4o-mini via LiveKit · Cartesia Sonic-3`
  `Demo mode · No calls placed · Meetings and CRM are not connected`
- States observed: `Connecting to your agent…`, `Your assistant is speaking`,
  `Listening to you`, `Thinking…`.

The VTT/transcript are the timed speech evidence. The frames are the visual
evidence. No continuous playback or audio listening is claimed.
