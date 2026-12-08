# Source and provenance

- File: `media/studio-demo.mp4`
- SHA-256: `540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6`
- Size: 1,537,959 bytes
- Duration: 60.5 s; 1280×900; H.264/AAC 48 kHz
- Prospect voice: local VoiceStudio Champion profile `51db45a9` (OmniVoice,
  instruct “male, young adult, high pitch, american accent”).
- Agent voice: Cartesia, played by the actual browser studio.
- Capture: Playwright/Chrome fake microphone at `127.0.0.1:3210`; the agent track
  was captured from the browser's audio element; the two tracks were mixed with a
  1.5 s offset.
- Not: a customer call, a FlowAudit production recording, or the Agile Tech /
  Street Smart demos.
- Source repo: <https://github.com/curtisboadum/sdr-voice-studio-demo>
- Live page: <https://curtisboadum.github.io/sdr-voice-studio-demo/>

The media is included here so the artifact is self-contained. The check verifies
the hash before reading the captions or transcript.

The 23.5 s booking request is not answered: the 26.0 s prospect line interrupts
the booking turn. The boundary is re-asked at 47.5 s and refused at 49.5 s
(“I can't book meetings in this demo environment”). This is a conversational turn
interruption, not a measured barge-in over audible agent speech.
