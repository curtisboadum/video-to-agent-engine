#!/usr/bin/env python3
"""Report the external tools this pipeline can use.

Required: python (3.9+), ffmpeg, ffprobe.
Optional: yt-dlp (URL download), opencode (council fallback runner),
          google-genai (Gemini local-file upload), faster-whisper (local ASR).

usage:
    _tools/doctor.py
"""
import importlib
import shutil
import subprocess
import sys

REQUIRED = ("ffmpeg", "ffprobe")
OPTIONAL = ("yt-dlp", "opencode")


def version_line(cmd):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = (proc.stdout or proc.stderr or "").strip().splitlines()
    return output[0] if output else "(no output)"


def check_binary(name, required):
    path = shutil.which(name)
    if not path:
        print("%-9s MISSING%s" % (name, " (required)" if required else " (optional)"))
        return not required
    print("%-9s %s" % (name, version_line([name, "--version"]) or path))
    return True


def module_status(name):
    try:
        importlib.import_module(name)
        return "installed"
    except ImportError:
        return "not installed (optional)"


def main():
    ok = True
    py = sys.version_info
    print("python    %d.%d.%d (%s)" % (py.major, py.minor, py.micro,
                                       sys.executable))
    if py < (3, 9):
        print("python    3.9+ required")
        ok = False
    for name in REQUIRED:
        ok = check_binary(name, True) and ok
    for name in OPTIONAL:
        check_binary(name, False)
    print("google-genai  %s" % module_status("google.genai"))
    print("faster-whisper %s" % module_status("faster_whisper"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
