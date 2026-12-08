# Reader A — SDR / voice studio demo (VoiceStudio Champion take)

*Scope: synthetic-prospect screen recording, not a customer call. Corrected file SHA-256 `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`. I inspected `contact.jpg` plus 31 full frames (listed in `reader-a-frames.md`) and read the new 14-cue VTT/transcript. I did not play the video continuously or listen to the audio. No Gemini, council, network, or external model calls were used.*

## 1. WHAT IS BEING BUILT

This is a product demo, not a build tutorial. It is a viewport-only screen recording of a single-page web app called `SDR / voice studio`, running in `LOCAL DEMO` mode, in which a voice sales-development agent has a discovery conversation with a synthetic prospect. The page starts on an idle hero with the headline `A conversation starts here.` and a `Start a test conversation` button. After the unseen start action, the card switches to a live-call panel with a waveform, one of four state labels (`Connecting to your agent...`, `Your assistant is speaking`, `Listening to you`, `Thinking...`), a small microphone-level indicator, and a `Disconnect` button. The agent greets the prospect across roughly `2.8–8.7 s` (`Hello.` / `I'm an AI sales assistant in a demo environment.` / `What does your business sell?`). At 9.5 s the prospect describes accounting software and referrals. At 15.0 s the agent says `That sounds interesting.` and asks who the prospect's typical clients are within the small business sector. At 23.5 s the prospect asks, `Can you book a meeting for me?` The VTT contains no answer to that request before the interruption. At 26.0 s the prospect says, `Sorry to interrupt, we also work with enterprise clients.` The agent responds at 29.4 s to the interruption, not to the booking request, and asks about the prospect's current sales process. At 47.5 s the prospect re-asks about booking; at 49.5 s the agent refuses. The agent offers to explore challenges and asks for the biggest prospecting challenge. The last sampled frame at 60.0 s is `Your assistant is speaking`; the file ends at 60.5 s with the prospect's answer still missing. The transcript identifies the prospect voice as the local VoiceStudio Champion profile `51db45a9`; no real caller is involved.

## 2. STACK AND PREREQUISITES

**On-screen footer, quoted exactly** (visible in every inspected frame, including `frame_t00m00s.jpg` and `frame_t00m50s.jpg`):

> `Deepgram Nova-3 · GPT-4o-mini via LiveKit · Cartesia Sonic-3`

> `Demo mode · No calls placed · Meetings and CRM are not connected`

| Component / prerequisite | Evidence | Status |
|---|---|---|
| `SDR / voice studio` | Header at top left, e.g. `frame_t00m00s.jpg` | VISIBLE |
| `LOCAL DEMO` | Badge at top right, e.g. `frame_t00m00s.jpg` | VISIBLE |
| `Deepgram Nova-3` | Footer | VISIBLE; the footer does not label its role |
| `GPT-4o-mini via LiveKit` | Footer | VISIBLE; the footer does not label its role |
| `Cartesia Sonic-3` | Footer; transcript header also identifies the agent voice as `Cartesia` | VISIBLE |
| VoiceStudio / OmniVoice, Champion profile `51db45a9` | Transcript header and method note only | NOT SHOWN on screen; local prospect voice, no UI or voice selector |
| Next.js | Transcript method note; a small black circular `N` badge sits at the lower left of every inspected frame | NOT SHOWN as text; framework name appears only in the transcript metadata, not on screen or in dialogue |
| Chrome | Transcript method note only | NOT SHOWN |
| Playwright | Transcript method note only | NOT SHOWN |
| Local URL `127.0.0.1:3210` | Transcript method note only; no address bar is visible | NOT SHOWN |
| Telephony / PSTN / SIP provider | None | NOT SHOWN; footer says `No calls placed` |
| CRM / calendar / meeting provider | None | NOT SHOWN; footer says `Meetings and CRM are not connected` |
| Authentication, database, hosting, analytics, observability | None | NOT SHOWN |
| Agent ID, prompt, model parameters, VAD or turn-detection settings | None | NOT SHOWN |

**Spoken stack names:** none. The only spoken self-description is the agent's line at `00:03.740`: `I'm an AI sales assistant in a demo environment.` No provider, model, framework, phone, CRM, or calendar name is spoken anywhere in the VTT. The names above are footer text, a logo-like badge, or transcript metadata, not dialogue.

**Prospect voice metadata:** the transcript identifies the prospect as `VoiceStudio Champion (local OmniVoice profile 51db45a9)`. The method note adds the instruct string `male, young adult, high pitch, american accent`. This is metadata; no voice name, profile ID, or voice selector appears in the UI.

**Captions and transcript:** the VTT is a sidecar file. No burned-in captions appear in any inspected frame, and no transcript pane or message history is visible in the 1280x900 viewport. The area below the call card contains the two footer lines and the persistent black `N` badge at lower left; no transcript text is visible.

**Media facts from the corrected local file:** SHA-256 `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`; 60.500 s; 1280x900; H.264; 30 fps; 1815 video frames; mono AAC at 48 kHz; 1,537,959 bytes. The file has an audio track; I did not listen to it. These are container facts, not visible UI.

**Prerequisites implied by the demo:** a browser with microphone access, a running local studio, a working agent backend, and the local VoiceStudio/OmniVoice profile for the synthetic prospect. The setup steps, accounts, keys, and installation are not shown; the UI only demonstrates that the assembled demo was already running.

## 3. COMMANDS AND CONFIG, VERBATIM

**NOT SHOWN.** No command line, terminal, shell prompt, package-manager command, dev-server command, build command, test command, deployment command, config file, `.env`, API key, project ID, agent ID, voice ID, prompt, VAD/turn-detection setting, or provider dashboard appears in any inspected frame. The recording is viewport-only: no browser chrome, address bar, tabs, bookmarks, extensions, or OS menu bar.

The only instruction-like text on screen is UI copy, not a command:

> `Allow microphone access when prompted.`

The local URL `127.0.0.1:3210` appears only in the transcript's method note, not in the video. No command or configuration value can be quoted verbatim from the video because none is visible.

## 4. BUILD ORDER

Times below are VTT timestamps in `mm:ss.mmm` form. Gaps are computed from VTT cue boundaries; the video does not label silence. Frame citations are the actual inspected JPEGs, one per second. The transcript itself warns that the UI state labels are not frame-accurate to the audio.

### 4.1 Page load and idle — 00:00

`frame_t00m00s.jpg` is already fully rendered: header, `LOCAL DEMO` badge, `YOUR SALES ASSISTANT`, `A conversation starts here.`, the explanatory sentence `Talk to your AI SDR. Test its voice, response time and how it listens before connecting your phone line.`, the `Start a test conversation` button, `Allow microphone access when prompted.`, and both footer lines. No navigation, spinner, skeleton, browser chrome, or page-load event is visible. **Page load itself is NOT SHOWN; the video starts on the loaded idle state.**

### 4.2 Connection — 00:02

- `frame_t00m02s.jpg` shows `Connecting to your agent...` with `Disconnect` and a low-amplitude waveform at 2.0 s.
- VTT's first agent cue starts at `00:02.780`. The sampled frame at 2.0 s is still connecting; `frame_t00m05s.jpg` shows speaking during the greeting.
- No cursor, pointer, click, button press, or microphone-permission dialog is visible in the sampled frames. The start trigger and permission grant are **NOT SHOWN**; any click between samples is not captured.

### 4.3 Greeting — 00:02.780 to 00:08.460

The transcript brief rounds the greeting to `2.8–8.7 s`; the VTT's final greeting cue ends at `08.460`, and I did not inspect a frame between 8.0 and 9.0 to resolve the tail.

- VTT `00:02.780–00:03.500` — Agent: `Hello.`
- VTT `00:03.740–00:06.700` — Agent: `I'm an AI sales assistant in a demo environment.`
- VTT `00:07.180–00:08.460` — Agent: `What does your business sell?`
- `frame_t00m05s.jpg` shows `Your assistant is speaking` with the tall olive waveform during the greeting; `frame_t00m07s.jpg` shows speaking at 7.0 s, 0.18 s before the final greeting cue begins.
- From `00:08.460` to `00:09.520` there is no VTT cue. `frame_t00m10s.jpg` shows `Listening to you` while the prospect's first answer is in progress.

### 4.4 Discovery turn 1 — 00:09.520 to 00:19.405

- VTT `00:09.520–00:15.000` — Prospect: `Hi, we sell accounting software to small businesses. Most of our leads come from referrals.`
- `frame_t00m10s.jpg` shows `Listening to you` during that prospect turn; `frame_t00m15s.jpg` is still listening at 15.0 s, the end of the prospect cue.
- VTT `00:15.005–00:16.365` — Agent: `That sounds interesting.`
- `frame_t00m16s.jpg` shows `Your assistant is speaking` during that short acknowledgment.
- VTT `00:16.845–00:19.405` — Agent: `Who are your typical clients within the small business sector?`
- `frame_t00m17s.jpg` shows `Your assistant is speaking` during that question.
- `frame_t00m20s.jpg` still shows speaking at 20.0 s, 0.595 s after the VTT question cue ends; this is an early example of the state-label lag.
- From `00:19.405` to `00:23.500` there is no VTT cue; `frame_t00m23s.jpg` shows `Listening to you`.

### 4.5 Booking-boundary turn 1 (unanswered) — 00:23.500 to 00:26.000

- VTT `00:23.500–00:25.390` — Prospect: `Can you book a meeting for me?`
- Frames `frame_t00m23s.jpg`, `frame_t00m24s.jpg`, and `frame_t00m25s.jpg` all show `Listening to you`. At 25.0 s the request is still in progress and the agent has not spoken.
- There is no agent cue between `00:23.500` and `00:29.440`. In the VTT, the agent does not answer the 23.5 s booking request before the interruption.
- `frame_t00m26s.jpg` shows `Thinking...` at 26.0 s as the next prospect line begins. The booking turn is pending, but the agent is not speaking.

### 4.6 Interruption — 00:26.000 to 00:29.430

- VTT `00:26.000–00:29.430` — Prospect: `Sorry to interrupt, we also work with enterprise clients.`
- `frame_t00m26s.jpg` shows `Thinking...`; `frame_t00m27s.jpg`, `frame_t00m28s.jpg`, and `frame_t00m29s.jpg` show `Listening to you`.
- The VTT contains no agent cue between the 23.5 s request and the 29.440 s response. The 26.0 s line therefore interrupts the **pending booking turn**, while the card is in `Thinking...`, before any agent answer cue appears. It is not a barge-in over audible agent speech.
- The transcript annotation says the same: the 00:26 prospect line interrupts the booking turn, the 00:23 request is not answered, and the agent instead responds to the interruption.
- `frame_t00m30s.jpg` shows `Thinking...` at 30.0 s, 0.56 s after the agent's response cue starts at `29.440`; `frame_t00m31s.jpg` shows `Your assistant is speaking`.

### 4.7 Response to interruption and discovery question 2 — 00:29.440 to 00:36.560

- VTT `00:29.440–00:33.520` — Agent: `No problem at all. It's great to hear you also work with enterprise clients.`
- Frames `frame_t00m31s.jpg` and `frame_t00m32s.jpg` show `Your assistant is speaking`. The agent is responding to the enterprise-client interruption, not to the 23.5 s booking request.
- VTT `00:33.680–00:36.560` — Agent: `What is your current sales process for reaching out to these prospects?`
- `frame_t00m36s.jpg` shows `Your assistant is speaking` during that question. The 23.5 s booking request remains unanswered.

### 4.8 Long listening gap — 00:36.560 to 00:47.500

- VTT has no cue for 10.94 s.
- Frames `frame_t00m47s.jpg` and `frame_t00m48s.jpg` show `Listening to you` with a near-flat meter.
- No silence timeout, re-prompt, hangup, or “are you still there?” behavior appears.

### 4.9 Booking-boundary turn 2 (re-ask and refusal) — 00:47.500 to 00:52.505

- VTT `00:47.500–00:49.450` — Prospect: `So there's no way to book a meeting?`
- `frame_t00m47s.jpg` shows `Listening to you` at 47.0 s, 0.5 s before the re-ask; `frame_t00m48s.jpg` and `frame_t00m49s.jpg` show listening during and just before the refusal.
- VTT `00:49.465–00:52.505` — Agent: `That's correct. I can't book meetings in this demo environment.`
- `frame_t00m49s.jpg` is listening at 49.0 s, 0.465 s before the refusal cue; `frame_t00m50s.jpg` shows `Thinking...` at 50.0 s, 0.535 s after the refusal starts; `frame_t00m51s.jpg` and `frame_t00m52s.jpg` show `Your assistant is speaking`.
- This is the first point in the recording where the booking boundary is verbally stated.

### 4.10 Final offer and clip end — 00:52.505 to clip end (60.5 s)

- VTT `00:53.065–00:57.385` — Agent: `But I can help you explore your sales process or any challenges you might be facing.`
- `frame_t00m53s.jpg` shows `Your assistant is speaking` at 53.0 s, 0.065 s before the offer cue; `frame_t00m55s.jpg` shows speaking during the offer.
- VTT `00:57.385–00:59.385` — Agent: `What's your biggest prospecting challenge right now?`
- `frame_t00m57s.jpg` shows speaking at 57.0 s, still in the offer; `frame_t00m59s.jpg` shows speaking during the final question; `frame_t01m00s.jpg` shows speaking after the VTT cue ends. The last sampled frame at 60.0 s is still speaking, 0.615 s after the VTT final cue ends at 59.385.
- The last sampled frame at 60.0 s is still speaking; the file ends at 60.5 s with no later state observed. The prospect never answers the final question in the VTT. There is no `Disconnect` click, no ended state, no summary, and no reset. **The clip ends mid-call.**

## 5. GOTCHAS

1. **The 23.5 s booking request gets no answer before the interruption.** VTT `00:23.500–00:25.390` has the prospect ask `Can you book a meeting for me?`; there is no agent cue until `00:29.440`, and that cue responds to the interruption (`No problem at all. It's great to hear you also work with enterprise clients.`). Frames `frame_t00m23s.jpg` through `frame_t00m25s.jpg` stay in `Listening to you`; `frame_t00m26s.jpg` is `Thinking...`. In the VTT, the agent does not complete an answer to the 23.5 s request.

2. **The 26.0 s line interrupts the pending booking turn, not audible agent speech.** VTT `00:26.000–00:29.430` has the prospect say `Sorry to interrupt, we also work with enterprise clients.` No agent cue exists in the VTT between `00:23.500` and `00:29.440`; `frame_t00m26s.jpg` is `Thinking...`, and `frame_t00m27s.jpg` through `frame_t00m29s.jpg` are `Listening to you`. The line interrupts the booking turn while the UI is thinking, before any agent answer cue appears. It is not a barge-in over audible agent speech and does not demonstrate cut-off TTS.

3. **The UI state labels lag the VTT.** `frame_t00m02s.jpg` is still `Connecting to your agent...` at 2.0 s while the first agent cue starts at `00:02.780`. `frame_t00m20s.jpg` is speaking at 20.0 s, 0.595 s after the agent question cue ends at `00:19.405`. `frame_t00m30s.jpg` is `Thinking...` at 30.0 s, 0.56 s after the agent response starts at `00:29.440`. `frame_t00m50s.jpg` is `Thinking...` at 50.0 s, 0.535 s after the refusal starts at `00:49.465`. `frame_t01m00s.jpg` is still speaking at 60.0 s, 0.615 s after the final cue ends at `00:59.385`. The transcript explicitly says the UI state labels are not frame-accurate to the audio.

4. **The first booking boundary is deferred to the re-ask.** The agent first says `I can't book meetings in this demo environment.` at `00:49.465`, after the 47.5 s re-ask. The 23.5 s request receives no verbal boundary and no visible decline; it goes unanswered while the agent responds to the interruption. A builder cannot tell from this clip whether that was a deliberate turn-taking choice, a dropped request, or a missing response path.

5. **No numeric response-time readout is visible.** The hero promises `Test its voice, response time and how it listens`, but the in-call card shows only qualitative states. `frame_t00m26s.jpg`, `frame_t00m30s.jpg`, and `frame_t00m50s.jpg` show `Thinking...` with no timer, milliseconds, turn counter, or latency bar. There is no numeric response-time readout anywhere in the inspected frames.

6. **Long silences pass without timeout behavior.** The largest gap is `00:36.560–00:47.500`, 10.94 s with no prospect speech; `frame_t00m47s.jpg` and `frame_t00m48s.jpg` remain `Listening to you`. Other gaps are `00:08.460–00:09.520` (1.06 s), `00:19.405–00:23.500` (4.095 s), and `00:59.385` to the 60.5 s clip end (1.115 s). No re-prompt, silence threshold, or hangup is visible.

7. **The last sampled UI state is speaking, not listening.** `frame_t01m00s.jpg` still shows `Your assistant is speaking`; the VTT final cue ends at `00:59.385`, but the card has not returned to listening by the last sampled second. There is no ended call, no duration, no summary, no transcript, and no reset-to-idle state. The recording stops rather than completes a call lifecycle.

8. **There is no transcript or “heard” confirmation in the UI.** The card shows only the current state; it does not show user bubbles, agent bubbles, ASR text, or a confidence indicator. A reviewer cannot verify what the agent actually heard from the frames. The only dialogue record is the sidecar VTT/transcript.

9. **The demo disclaimers remain on screen during the live conversation.** `frame_t00m50s.jpg` still shows `Demo mode · No calls placed · Meetings and CRM are not connected` while the agent is speaking. The disclaimers are persistent chrome, not a one-time landing-page notice.

10. **The waveform is qualitative, not a calibrated measurement.** It is a set of olive bars that grows while speaking and flattens while listening or thinking. `frame_t00m05s.jpg` shows tall bars during speech; `frame_t00m47s.jpg` and `frame_t00m48s.jpg` show a near-flat meter during the long listening gap. There are no units, levels, or timing marks, so it cannot be used to judge audio quality or latency.

11. **The agent's response to the interruption is generic and drops the booking thread.** The agent says `No problem at all. It's great to hear you also work with enterprise clients.` and then asks about the current sales process. It never mentions the 23.5 s booking request in that response. This is a conversational oddity visible in the VTT, not a technical failure, but it is the behavior a reviewer should scrutinize.

12. **The greeting is split into three VTT cues with short gaps.** `Hello.` at `2.780`, `I'm an AI sales assistant in a demo environment.` at `3.740`, and `What does your business sell?` at `7.180` are separate cues. The sampled frames at 5.0 s and 7.0 s both show speaking, so the card does not mark these as separate turns; a reviewer should not treat each cue as a separate turn.

## 6. WHAT THE VIDEO DOES NOT SHOW

**Code.** NOT SHOWN. No source files, editor, file tree, terminal, package manifest, build output, or test output appear in any frame. The video demonstrates behavior only; it does not teach or expose the implementation.

**Framework, runtime, and deployment.** NOT SHOWN on screen. The transcript method note says Next.js at `127.0.0.1:3210`, but there is no address bar, dev-server log, hosting dashboard, domain, TLS certificate, or production deployment in the frames. A black circular `N` badge at the lower left is consistent with a framework dev indicator, but no framework name is legible.

**Provider setup.** NOT SHOWN. There is no Deepgram, LiveKit, Cartesia, or VoiceStudio console; no account/project selection; no agent ID, voice ID, prompt, system message, tool definition, VAD threshold, turn-detection setting, interruption setting, or latency budget. The footer lists names, not configuration. The transcript names the prospect profile `51db45a9`, but no UI exposes it. A builder cannot reproduce the agent or the prospect voice from this video.

**Credentials and authentication.** NOT SHOWN. No API keys, tokens, `.env` file, OAuth consent, login screen, workspace selector, or user account appears. The `LOCAL DEMO` badge suggests a local mode, but the authentication model is not demonstrated. There is no indication of how provider keys are stored or scoped.

**Booking and CRM.** NOT SHOWN, and explicitly disabled. The footer says `Meetings and CRM are not connected`; the 23.5 s booking request receives no answer before the interruption, and the 47.5 s re-ask is refused at 49.465. No calendar availability lookup, event creation, CRM contact/lead write, webhook, callback scheduling, or human handoff is shown. Whether the unanswered first request was a hard-coded boundary, a missing tool, a turn-taking choice, or a dropped response cannot be determined from the video.

**Telephony and the phone line.** NOT SHOWN. No phone number, dialer, SIP/PSTN provider, inbound or outbound call, transfer, voicemail, or call recording control appears. The footer says `No calls placed`. The hero's promise to test the agent `before connecting your phone line` is not followed by any phone-line connection flow.

**A real customer.** NOT SHOWN. The transcript header says `Prospect: VoiceStudio Champion (local OmniVoice profile 51db45a9)` and `Synthetic prospect; no real caller.` The VTT shows clean, scripted prose with no filler or repair; I did not listen to the audio, so I cannot assess accent, background noise, or crosstalk. This is a synthetic-prospect demo, not a customer call, and it provides no evidence about real-caller behavior or consent.

**Audio retention and privacy.** NOT SHOWN. There is no recording indicator, consent capture, retention or deletion policy, transcript storage, PII handling, redaction, or data-flow disclosure in the UI. The agent says it is an AI assistant in a demo environment, but there is no recording-consent language. The video file itself contains an audio track, yet the product gives no visible indication of whether or how that audio is retained.

**What happens outside the edited clip.** NOT SHOWN. The video starts on an already-loaded page and ends mid-call. Missing: page load, the start click, microphone permission, device selection, connection handshake, provider errors, ASR failures, network loss, reconnect, barge-in over audible agent speech, silence timeout, `Disconnect`, post-call summary, transcript export, reset, and any analytics or follow-up. There is also no example of the agent completing a booking answer: the first request receives no answer before the interruption, and the second is a refusal. There is no evidence of what the studio does after the clip stops.

**Latency, audio quality, and ASR accuracy.** NOT ASSESSED. I did not listen to the audio track. The transcript method note says the prospect and agent tracks were captured separately and mixed with a 1.5 s offset, and it explicitly says the UI state labels are not frame-accurate to the audio. The VTT timeline reflects a constructed mix, not a measured round-trip latency. The frames cannot establish voice naturalness, transcription accuracy, endpointing quality, or real network behavior.

**UI completeness and production concerns.** NOT SHOWN. There is no error state, permission-denied state, muted state, reconnecting state, ended state, transcript pane, call timer, turn counter, settings panel, agent/voice selector, mobile or alternate-viewport layout, visible keyboard-focus treatment, screen-reader affordance, multi-user/tenant handling, cost display, rate limiting, logging, tracing, or test evidence. The only viewport shown is 1280x900 desktop; mobile and accessibility behavior are unknown.
