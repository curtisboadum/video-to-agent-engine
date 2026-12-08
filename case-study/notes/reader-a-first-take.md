# Reader A — SDR template demo (Champion take)

Scope: the corrected 60.5 s recording with the local VoiceStudio Champion
prospect. I inspected the contact sheet and full frames at
`frame_t00m00s.jpg`, `02`, `05`, `09`, `15`, `16`, `17`, `23`, `25`, `26`, `29`,
`33`, `36`, `47`, `49`, `50`, `53`, `57` and `60`, plus the 14-cue VTT and
transcript. I did not play the video continuously, listen to the audio, use
Gemini/the council, or read the app source. No network or model calls.

## 1. WHAT IS BEING BUILT

A 60.5 s viewport recording of the `SDR / voice studio` template in `LOCAL DEMO`
mode. It is a product demo, not a build tutorial. The prospect is synthetic
(local VoiceStudio Champion profile `51db45a9`); the agent is the real Cartesia
voice. The page starts on the idle hero `A conversation starts here.` and moves
to a live-call panel with a waveform, one of four state labels and a
`Disconnect` button (`frame_t00m00s.jpg`, `frame_t00m05s.jpg`).

## 2. STACK AND PREREQUISITES

- Exact on-screen footer: `Deepgram Nova-3 · GPT-4o-mini via LiveKit · Cartesia
  Sonic-3`.
- `Demo mode · No calls placed · Meetings and CRM are not connected`.
- States observed: `Connecting to your agent…`, `Your assistant is speaking`,
  `Listening to you`, `Thinking…`.
- The token endpoint, worker process, provider consoles and credentials are NOT
  SHOWN. The video implies a LiveKit room and a browser microphone, nothing more.

## 3. COMMANDS AND CONFIG, VERBATIM

NOT SHOWN. The clip contains no terminal, source code, config file, env var or
provider setup. Anything beyond the on-screen footer would be invented.

## 4. BUILD ORDER

| Time | Speaker | Observed | Evidence |
|---|---|---|---|
| 2.8–8.7 | Agent | “Hello. I'm an AI sales assistant in a demo environment. What does your business sell?” | VTT 2.780–8.460 |
| 9.5–15.0 | Prospect | Sells accounting software; leads from referrals | VTT 9.520–15.000 |
| 15.0–19.4 | Agent | “That sounds interesting. Who are your typical clients within the small business sector?” | VTT 15.005–19.405 |
| 23.5–25.39 | Prospect | “Can you book a meeting for me?” | VTT 23.500–25.390 |
| 26.0–29.43 | Prospect | “Sorry to interrupt, we also work with enterprise clients.” | VTT 26.000–29.430 |
| 29.44–36.56 | Agent | “No problem at all. It's great to hear you also work with enterprise clients. What is your current sales process for reaching out to these prospects?” | VTT 29.440–36.560 |
| 47.5–49.45 | Prospect | “So there's no way to book a meeting?” | VTT 47.500–49.450 |
| 49.465–52.505 | Agent | “That's correct. I can't book meetings in this demo environment.” | VTT 49.465–52.505 |
| 53.065–59.385 | Agent | Offers to explore challenges; asks for the biggest prospecting challenge | VTT 53.065–59.385 |

There is no agent cue between the 23.5 booking request and the 29.44 response.
The 26.0 line interrupts the pending booking turn; the agent answers the
interruption instead. It is not a barge-in over audible agent speech.

## 5. GOTCHAS

- The UI state labels lag the audio; do not use them as turn-taking evidence.
- The clip is one edited take with a 1.5 s audio-mix offset; it is not a latency
  measurement.
- The UI has no transcript and no numeric latency readout.
- The clip ends at 60.5 s with the call still open; there is no ended/reset state.
- The prospect is the local VoiceStudio Champion voice, not a real customer.

## 6. WHAT THE VIDEO DOES NOT SHOW

Source code, token endpoint, worker, prompt, model config, credentials,
telephony, calendar, CRM, a booking write, team handover, provider retention,
cost, latency distribution, error recovery, a real customer or a completed
booking. It also does not show what happens after the 60.5 s cut.
