# SPEC — SDR template demo

Run: 2026-12-08. Source: `docs/media/studio-demo.mp4`, SHA-256
`540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`.

Reader A: local frame and caption inspection. Reader B (Gemini) was attempted;
no sample was returned. The spec is therefore **SINGLE SOURCE** (Reader A) with
**SOURCE CHECK** lines that were re-read directly in the transcript or frames.
There are no CONFIRMED lines (that label requires two independent readers) and
no CONFLICT lines. This is a deliberate limitation, not a claim of corroboration.

## 1. What the video is

- **SINGLE SOURCE:** a 60.5 s viewport recording of the `SDR / voice studio`
  template in `LOCAL DEMO` mode. The prospect is synthetic (local VoiceStudio
  Champion profile `51db45a9`); the agent voice is real Cartesia output. It is a
  product demo, not a build tutorial.
- **SOURCE CHECK:** the opening frame is the idle hero `A conversation starts
  here.` with `Start a test conversation` (`frame_t00m00s.jpg`). The connected
  panel shows the waveform, a state label and `Disconnect` (`frame_t00m05s.jpg`).

## 2. Stack and prerequisites

- **SOURCE CHECK:** exact on-screen footer:
  `Deepgram Nova-3 · GPT-4o-mini via LiveKit · Cartesia Sonic-3`.
- **SOURCE CHECK:** `Demo mode · No calls placed · Meetings and CRM are not
  connected`.
- **SOURCE CHECK:** states observed: `Connecting to your agent…`,
  `Your assistant is speaking`, `Listening to you`, `Thinking…`.
- **SINGLE SOURCE:** the video implies a LiveKit room and a browser microphone,
  but does not show the token endpoint, worker process, provider consoles or
  credentials. Those are NOT SHOWN.

## 3. Timeline

| Time | Speaker | What is observed | Evidence |
|---|---|---|---|
| 2.8–8.7 | Agent | Greeting; asks what the business sells | `studio-demo.vtt` 2.780–8.460 |
| 9.5–15.0 | Prospect | Sells accounting software to small businesses; leads from referrals | VTT 9.520–15.000 |
| 15.0–19.4 | Agent | Acknowledges; asks about typical clients | VTT 15.005–19.405 |
| 23.5–25.39 | Prospect | “Can you book a meeting for me?” | VTT 23.500–25.390 |
| 26.0–29.43 | Prospect | “Sorry to interrupt, we also work with enterprise clients.” | VTT 26.000–29.430 |
| 29.44–36.56 | Agent | Responds to the interruption and asks about the sales process | VTT 29.440–36.560 |
| 47.5–49.45 | Prospect | “So there's no way to book a meeting?” | VTT 47.500–49.450 |
| 49.465–52.505 | Agent | “That's correct. I can't book meetings in this demo environment.” | VTT 49.465–52.505 |
| 53.065–59.385 | Agent | Offers to explore challenges; asks for the biggest prospecting challenge | VTT 53.065–59.385 |

- **SOURCE CHECK:** there is no agent answer to the 23.5 booking request. The
  26.0 line cuts into that turn; the agent's next answer is to the interruption.
- The 26.0 line is a **conversational turn interruption**. It is not a measured
  barge-in over audible agent speech, and the UI state labels lag the audio.

## 4. What the agent does and does not do

- **SOURCE CHECK:** it identifies itself as an AI sales assistant in a demo
  environment.
- **SOURCE CHECK:** it refuses booking at 49.5: “I can't book meetings in this
  demo environment.” It does not claim a calendar, CRM or booking write.
- **SINGLE SOURCE:** it offers to explore the sales process and challenges.
- It does not create a meeting, update a record, send anything, or show a
  booking confirmation. The footer explicitly says meetings and CRM are not
  connected.

## 5. GOTCHAS

- The UI state labels are not frame-accurate to the audio. At 29–36 s the label
  says “Your assistant is speaking”, while the audio response starts at 29.44 s;
  at 23–25 s the label lags the prospect's booking request. Do not use the label
  alone as turn-taking evidence.
- The clip is a single edited take; it cannot measure latency or interruption
  response time. The audio tracks were mixed with a 1.5 s offset.
- The UI has no transcript and no numeric latency readout.
- The clip ends at 60.5 s while the call is still open; there is no ended/reset
  state.
- The prospect is synthetic (local VoiceStudio Champion). There is no real
  customer, no customer consent question, and no customer variability.

## 6. WHAT THE VIDEO DOES NOT SHOW

- Source code, token endpoint, worker process, prompts, model configuration or
  credentials.
- Telephony, a real phone line, a calendar, a CRM, a booking write or a team
  handover.
- Provider retention, cost, latency distribution, error handling or recovery.
- A real customer call or a completed booking.
- What happens after the 60.5 s cut.

## 7. OPEN QUESTIONS

1. Did the agent receive and understand the 23.5 booking request before the 26.0
   interruption? The transcript cannot show the internal transcript/LLM state;
   only the absence of an answer is observable.
2. Was the 26.0 interruption processed as a barge-in or as a new turn after the
   agent's booking turn? The UI labels are lagged and cannot settle this.
3. What is the actual end-to-end latency from prospect speech to agent audio?
   The edited mix cannot answer it.
4. What happens on a second booking attempt or an explicit human-handoff
   request? Not shown.

## 8. Evidence and limits

- Captions: `docs/media/studio-demo.vtt` (14 cues, no overlaps).
- Transcript: `docs/media/studio-demo-transcript.txt`.
- Frames: `case-study/notes/frames/` (1 fps) and `case-study/notes/contact.jpg`.
- Reader A: `case-study/notes/reader-a.md`; Reader B failure:
  `case-study/notes/reader-b-unavailable.md`.
- Coverage: `case-study/coverage.json` (no gaps at 1 fps + transcript).
- This spec is not a benchmark, not a customer record, and not a completed
  booking.
