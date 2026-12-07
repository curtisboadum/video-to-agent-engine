---
description: Produce a proposed skill from a video for human review (two-reader pipeline + advisory LLM council)
agent: build
---

Invoke the `video-to-agent` skill now via the Skill tool, then follow it exactly for this input:

$ARGUMENTS

The first argument is the video URL or local file path; anything after it is the GOAL (e.g., "turn into a reusable skill", "capture the style", "summarize the knowledge"). If no arguments were provided, ask the user for the video URL and what they want out of it before doing anything else.
