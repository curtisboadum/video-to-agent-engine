# Reader A handoff (VoiceStudio Champion take)

## Scope

- Role: Reader A in a video-to-agent run.
- Worktree: `/Users/curtis/Code/_review/2026-12-07-public-repos/worktrees/engine-case`
- Corrected source video: `docs/media/studio-demo.mp4`.
- Verified SHA-256: `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6` (matches the hash supplied with this take).
- Corrected captions: `docs/media/studio-demo.vtt` (14 cues).
- Corrected transcript/metadata: `docs/media/studio-demo-transcript.txt`.
- Visual evidence: `case-study/notes/contact.jpg` plus 31 full frames, enumerated below and in `reader-a-frames.md`.
- Outputs: `case-study/notes/reader-a.md`, `case-study/notes/reader-a-frames.md`, and this handoff.
- No Gemini, council, network, or external model calls were made or consulted by this reader. No repository source code was inspected. No media or source file was modified.

## Commands run

```bash
cd /Users/curtis/Code/_review/2026-12-07-public-repos/worktrees/engine-case

shasum -a 256 docs/media/studio-demo.mp4

ffprobe -v error \
  -show_entries format=duration,size \
  -show_entries stream=index,codec_type,codec_name,width,height,avg_frame_rate,nb_frames,channels,sample_rate \
  -of default=noprint_wrappers=1 docs/media/studio-demo.mp4

ls -la case-study/notes/
ls case-study/notes/frames/ | wc -l

sips -g pixelWidth -g pixelHeight \
  case-study/notes/contact.jpg \
  case-study/notes/frames/frame_t00m26s.jpg \
  case-study/notes/frames/frame_t00m50s.jpg \
  case-study/notes/frames/frame_t00m60s.jpg
```

## File reads

- `docs/media/studio-demo.vtt` — read in full with the session file-read tool.
- `docs/media/studio-demo-transcript.txt` — read in full with the session file-read tool.
- `case-study/notes/contact.jpg` — inspected with the session image reader.
- Full frames inspected with the session image reader, in seconds: `00`, `02`, `05`, `07`, `10`, `15`, `16`, `17`, `20`, `23`, `24`, `25`, `26`, `27`, `28`, `29`, `30`, `31`, `32`, `36`, `47`, `48`, `49`, `50`, `51`, `52`, `53`, `55`, `57`, `59`, `60`.

## Technical observations from the corrected file

- Duration: `60.500000` s.
- Video: H.264, 1280x900, 30/1 fps, 1815 frames.
- Audio: AAC, 48 kHz, 1 channel. The track exists; I did not listen to it.
- Container size: 1,537,959 bytes.
- All 61 frame files from `frame_t00m00s.jpg` through `frame_t00m60s.jpg` are present; I inspected 31 of them. Sampled frames are 1280x900 JPEGs; contact sheet is 1600x2925 JPEG.
- The VTT has 14 cues. The first agent cue starts at `00:02.780`; the final cue ends at `00:59.385`.
- The transcript identifies the prospect as `VoiceStudio Champion (local OmniVoice profile 51db45a9)`, with the method-note instruct string `male, young adult, high pitch, american accent`. The agent voice is identified as Cartesia.
- The transcript explicitly says the 00:26 prospect line interrupts the booking turn, the 00:23 booking request is not answered, and the agent responds to the interruption. It also says the UI state labels are not frame-accurate to the audio.

## Key evidence for the requested determinations

- **Greeting:** VTT `00:02.780–00:03.500` — `Hello.`; `00:03.740–00:06.700` — `I'm an AI sales assistant in a demo environment.`; `00:07.180–00:08.460` — `What does your business sell?` The brief rounds the greeting to 2.8–8.7 s; the final VTT cue ends at 8.460. Frames `frame_t00m05s.jpg` and `frame_t00m07s.jpg` show speaking.
- **Prospect answer:** VTT `00:09.520–00:15.000` — `Hi, we sell accounting software to small businesses. Most of our leads come from referrals.` `frame_t00m10s.jpg` and `frame_t00m15s.jpg` show listening.
- **Agent response:** VTT `00:15.005–00:16.365` — `That sounds interesting.`; `00:16.845–00:19.405` — `Who are your typical clients within the small business sector?` Frames `frame_t00m16s.jpg` and `frame_t00m17s.jpg` show speaking.
- **23.5 s request:** VTT `00:23.500–00:25.390` — `Can you book a meeting for me?` Frames `frame_t00m23s.jpg`, `frame_t00m24s.jpg`, and `frame_t00m25s.jpg` show `Listening to you`.
- **26.0 s interruption:** VTT `00:26.000–00:29.430` — `Sorry to interrupt, we also work with enterprise clients.` `frame_t00m26s.jpg` shows `Thinking...`; frames `frame_t00m27s.jpg` through `frame_t00m29s.jpg` show `Listening to you`.
- **No answer to the 23.5 s request:** no agent cue exists between `00:23.500` and `00:29.440`. The first subsequent agent cue at `00:29.440` responds to the interruption (`No problem at all. It's great to hear you also work with enterprise clients.`), not to the booking request.
- **No barge-in over audible agent speech:** at 26.0 s the UI is `Thinking...`, not `Your assistant is speaking`, and the VTT has no agent cue. The line interrupts the pending booking turn before any agent answer cue appears. It is not evidence of cut-off TTS or overlap handling.
- **Agent response to interruption:** VTT `00:29.440–00:33.520`; `frame_t00m31s.jpg` and `frame_t00m32s.jpg` show speaking. `frame_t00m30s.jpg` shows `Thinking...` at 30.0 s, 0.56 s after the cue starts.
- **Re-ask and refusal:** VTT `00:47.500–00:49.450` — `So there's no way to book a meeting?`; VTT `00:49.465–00:52.505` — `That's correct. I can't book meetings in this demo environment.` Frames `frame_t00m47s.jpg` through `frame_t00m49s.jpg` show listening; `frame_t00m50s.jpg` shows `Thinking...`; `frame_t00m51s.jpg` and `frame_t00m52s.jpg` show speaking.
- **Final state:** VTT `00:57.385–00:59.385` — `What's your biggest prospecting challenge right now?` `frame_t00m57s.jpg`, `frame_t00m59s.jpg`, and `frame_t00m60s.jpg` show speaking. The last sampled frame at 60.0 s is still speaking; the clip ends at 60.5 s with no ended state.

## Limits

- **No continuous playback and no audio listening.** All dialogue is quoted from the sidecar VTT/transcript. I cannot attest to voice naturalness, audio quality, ASR accuracy, background noise, or whether the audio track exactly matches the VTT.
- **One-frame-per-second sampling.** I inspected only the listed frames. Sub-second transitions are not fully observed; exact transition times are not claimed beyond what a frame or VTT cue shows.
- **UI labels are not frame-accurate.** The transcript says so, and the samples show it: `frame_t00m02s.jpg` is connecting while the VTT cue starts at 2.780; `frame_t00m20s.jpg` is speaking 0.595 s after the question cue ends; `frame_t00m30s.jpg` is thinking 0.56 s after the response cue starts; `frame_t00m50s.jpg` is thinking 0.535 s after the refusal starts; `frame_t00m60s.jpg` is speaking 0.615 s after the final cue ends.
- **No latency measurement.** The transcript says the prospect and agent tracks were captured separately and mixed with a 1.5 s offset. The VTT timeline is a constructed mix, not measured round-trip latency.
- **No proof of internal state.** Because the 23.5 s booking request has no agent cue and the UI moves from listening to thinking, I can say the request is unanswered in the artifact. I cannot determine whether the agent was thinking, stalled, dropped the request, or was configured not to answer it.
- **Framework/tooling claims are metadata-limited.** `Next.js`, `Playwright`, `Chrome`, VoiceStudio/OmniVoice, and `127.0.0.1:3210` come only from the transcript method note/header. The frames show no browser chrome, terminal, framework label, or voice selector.
- **Synthetic prospect.** The transcript header says `Prospect: VoiceStudio Champion (local OmniVoice profile 51db45a9)` and `Synthetic prospect; no real caller.` Nothing here is evidence from a real customer call.
- **No repository-source inference.** I did not read the implementation to fill gaps. Anything not visible, spoken, or stated in the transcript metadata is marked `NOT SHOWN` in `reader-a.md`.

## Files created / updated

- `case-study/notes/reader-a.md` — revised six-section analysis for the VoiceStudio Champion take.
- `case-study/notes/reader-a-frames.md` — revised frame-by-frame inspection log.
- `case-study/notes/HANDOFF.md` — this file.

`case-study/notes/reader-b-unavailable.md`, `case-study/notes/frames.json`, `case-study/notes/frames.sha256`, `case-study/notes/contact.sha256`, and `case-study/notes/transcript-segments.json` were present but were not created, edited, or used by this reader.
