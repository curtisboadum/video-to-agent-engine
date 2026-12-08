#!/usr/bin/env python3
"""Build the static case-study page from the actual run artifacts.

Run from the repository root: `python3 case-study/build_page.py`.
It copies the published media/notes into docs/ and writes docs/index.html.
It does not invent content: SPEC, coverage and QA are read from the run files.
"""
import hashlib
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "case-study"
DOCS = ROOT / "docs"
NOTES = DOCS / "notes"
MEDIA = DOCS / "media"


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review_card(review, number):
    if not review:
        return (
            '<article class="review"><h3>Reviewer %d</h3>'
            "<p>Unparseable verdict; the gate counts this as a failure.</p></article>"
            % number
        )
    scores = review.get("scores") or {}
    rows = "".join(
        "<tr><th>%s</th><td>%s</td></tr>" % (html.escape(k), html.escape(str(v)))
        for k, v in scores.items()
    )
    critical = review.get("critical_issues") or []
    issues = "".join("<li>%s</li>" % html.escape(str(x)) for x in critical) or "<li>None</li>"
    notes = html.escape(str(review.get("notes") or ""))
    return (
        '<article class="review"><h3>Reviewer %d</h3>'
        '<table class="scores">%s</table>'
        '<p class="small">Critical issues:</p><ul>%s</ul>'
        '<p class="small">%s</p></article>' % (number, rows, issues, notes)
    )


def main():
    DOCS.mkdir(exist_ok=True)
    NOTES.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(parents=True, exist_ok=True)

    # Published media and text.
    for name in ("studio-demo.mp4", "studio-demo-poster.jpg", "studio-demo.vtt",
                 "studio-demo-transcript.txt"):
        if not (MEDIA / name).exists():
            raise SystemExit("missing docs/media/%s" % name)
    for name in ("SPEC.md", "coverage.json", "qa.json"):
        copy(CASE / name, DOCS / name)
    for name in ("reader-a.md", "reader-b-unavailable.md", "source-check.md",
                 "frame-ocr.json", "frames.json", "frames.sha256",
                 "native-coverage.json", "contact.sha256", "path-map.md",
                 "manifest.txt", "contact.jpg"):
        src = CASE / "notes" / name
        if not src.exists():
            src = ROOT / "case-study-artifact" / "notes" / name
        copy(src, NOTES / name)

    spec = (CASE / "SPEC.md").read_text()
    coverage = json.loads((CASE / "coverage.json").read_text())
    native = json.loads((CASE / "notes" / "native-coverage.json").read_text())
    qa = json.loads((CASE / "qa.json").read_text())
    reviews = qa.get("reviews") or []
    cards = "\n".join(review_card(r, i + 1) for i, r in enumerate(reviews))
    gaps = coverage.get("gaps", [])
    exhaust = coverage.get("exhaust_windows", [])
    n_cov = native.get("coverage") or {}
    review_count = len(reviews)

    # Hash all published files.
    published = [
        MEDIA / "studio-demo.mp4", MEDIA / "studio-demo-poster.jpg",
        MEDIA / "studio-demo.vtt", MEDIA / "studio-demo-transcript.txt",
        DOCS / "SPEC.md", DOCS / "coverage.json", DOCS / "qa.json",
        NOTES / "reader-a.md", NOTES / "reader-b-unavailable.md",
        NOTES / "source-check.md", NOTES / "contact.jpg",
        NOTES / "manifest.txt", NOTES / "frame-ocr.json",
        NOTES / "frames.json", NOTES / "frames.sha256",
        NOTES / "native-coverage.json", NOTES / "contact.sha256",
        NOTES / "path-map.md",
    ]
    sums = "".join("%s  %s\n" % (sha256(p), p.relative_to(DOCS)) for p in published)
    (DOCS / "SHA256SUMS").write_text(sums)

    template = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Case study — SDR phone-agent template demo</title>
<meta name="description" content="One real video-to-agent run: the SDR phone-agent template demo, with the actual SPEC, coverage, frame evidence and split QA verdict.">
<style>
  :root{--ink:#18201f;--muted:#5d6a66;--paper:#f5f2ea;--panel:#fffdf7;--line:#d8d2c4;--accent:#185c8a;--warn:#8a3b12;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;--serif:Georgia,"Times New Roman",serif}
  *{box-sizing:border-box} body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 var(--sans)} a{color:var(--accent);text-underline-offset:3px} code,pre{font-family:var(--mono)} .wrap{width:min(1000px,calc(100% - 40px));margin:0 auto}
  header{border-bottom:1px solid var(--line);padding:18px 0}.top{display:flex;justify-content:space-between;gap:16px;align-items:baseline}.brand{font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:13px}.tag{color:var(--muted);font-size:13px}
  .hero{padding:54px 0 34px;border-bottom:1px solid var(--line)}.kicker{margin:0 0 14px;color:var(--accent);font:700 12px/1.2 var(--sans);letter-spacing:.14em;text-transform:uppercase}h1{margin:0;font:400 clamp(36px,6vw,62px)/1.02 var(--serif);letter-spacing:-.03em;max-width:900px}h1 em{color:var(--accent);font-style:italic}.lede{max-width:720px;margin:20px 0 0;color:var(--muted);font-size:19px}.meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}.chip{border:1px solid var(--line);background:var(--panel);padding:6px 10px;font:12px/1.3 var(--mono);color:var(--muted)}
  section{padding:34px 0;border-bottom:1px solid var(--line)}h2{margin:0 0 14px;font:600 23px/1.2 var(--serif)}h3{margin:0 0 8px;font-size:15px}p{margin:0 0 12px}.small{font-size:13px;color:var(--muted)}
  video{width:100%;height:auto;border:1px solid var(--line);background:#000}.caption{font-size:13px;color:var(--muted);margin-top:8px}
  table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--line)}th{color:var(--muted);font-size:12px;letter-spacing:.06em;text-transform:uppercase}
  .panel{background:var(--panel);border:1px solid var(--line);padding:18px}.grid{display:grid;grid-template-columns:1.1fr .9fr;gap:24px}@media(max-width:760px){.grid{grid-template-columns:1fr}}
  pre{background:#141b19;color:#e9f2ee;padding:16px;overflow:auto;max-height:560px;font-size:12px;line-height:1.5;border-radius:4px}
  details{border:1px solid var(--line);background:var(--panel);padding:14px 16px}summary{cursor:pointer;font-weight:600}
  .review{border:1px solid var(--line);background:var(--panel);padding:16px;margin:14px 0}.scores th{width:42%}.review ul{margin:6px 0 10px 18px;padding:0}.review li{margin:5px 0}
  .verdict{display:inline-block;background:#8a3b12;color:#fff;padding:4px 8px;font:700 12px/1.2 var(--sans);letter-spacing:.08em;text-transform:uppercase}
  .note{border-left:3px solid var(--warn);background:#fff8ef;padding:13px 16px;color:#4b2a17}
  .two{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:760px){.two{grid-template-columns:1fr}}
  footer{padding:28px 0 46px;color:var(--muted);font-size:13px}.dl a{display:inline-block;margin:0 12px 8px 0}
</style>
</head>
<body>
<header><div class="wrap top"><span class="brand">video-to-agent-engine / case study</span><span class="tag">ONE REAL RUN · 2026-12-08</span></div></header>
<main class="wrap">
<section class="hero">
<p class="kicker">SDR phone-agent template</p>
<h1>One real demo,<br><em>read, covered and QA'd.</em></h1>
<p class="lede">The engine ran on the actual SDR template demo: a local VoiceStudio Champion prospect, the real Cartesia agent, 60.5 seconds. This page carries the source, the labeled SPEC, the coverage and the split QA verdict. It does not turn the run into a benchmark.</p>
<div class="meta"><span class="chip">60.5 s · 1280×900</span><span class="chip">source SHA-256 540237fa…</span><span class="chip">SINGLE SOURCE</span><span class="chip">QA split: REJECT / PASS</span></div>
</section>
<section>
<h2>Source</h2>
<video controls playsinline preload="metadata" poster="media/studio-demo-poster.jpg" aria-label="SDR template demo with a synthetic VoiceStudio Champion prospect">
<source src="media/studio-demo.mp4" type="video/mp4">
<track kind="captions" src="media/studio-demo.vtt" srclang="en" label="English" default>
</video>
<p class="caption">Actual browser studio · synthetic prospect (local VoiceStudio Champion profile 51db45a9) · actual Cartesia agent · no real caller. <a href="media/studio-demo-transcript.txt">Transcript</a> · <a href="media/studio-demo.vtt">Captions</a></p>
</section>
<section class="grid">
<div>
<h2>What the engine did</h2>
<table>
<tr><th>Stage</th><th>Actual result</th></tr>
<tr><td>Reader A</td><td>Local frame and caption inspection: 61 one-fps frames, 14 cues, contact sheet. No continuous playback or listening claim.</td></tr>
<tr><td>Reader B</td><td>Gemini attempted; the key authenticated, but <code>generateContent</code> returned 404 for the current IDs and the SDK returned no sample in 180 s. No media uploaded. No substitute model.</td></tr>
<tr><td>SPEC</td><td>Every line is SINGLE SOURCE or SOURCE CHECK. No CONFIRMED or CONFLICT lines. Open questions retained.</td></tr>
<tr><td>Frames</td><td>__NATIVE_COUNT__ decoded frames at native rate: first __NATIVE_FIRST__ s, last __NATIVE_LAST__ s, largest step __NATIVE_GAP__ s, __GAPS__ gaps. The extractor measures every timestamp from FFmpeg’s own output and never seeks.</td></tr>
<tr><td>Coverage</td><td>Exact mode (<code>[t, t+interval)</code>): __GAPS__ gaps, __EXHAUST__ exhaust windows; the committed 61-frame 1 fps set plus 14 timed segments.</td></tr>
<tr><td>QA</td><td>__REVIEW_COUNT__ reviewers: one REJECT, one 10/10 PASS. The gate is split; no PASS is claimed. The artifact check is green.</td></tr>
</table>
</div>
<aside class="panel">
<h2>Run facts</h2>
<p><strong>Source:</strong> SDR template demo, 60.5 s.</p>
<p><strong>Prospect:</strong> local VoiceStudio Champion profile <code>51db45a9</code> (OmniVoice).</p>
<p><strong>Agent:</strong> actual Cartesia voice from the browser.</p>
<p><strong>Evidence:</strong> <a href="SPEC.md">SPEC.md</a> · <a href="coverage.json">coverage.json</a> · <a href="qa.json">qa.json</a> · <a href="SHA256SUMS">SHA256SUMS</a>.</p>
<p class="small">The recording was mixed with a 1.5 s offset; it is not a latency measurement.</p>
</aside>
</section>
<section>
<h2>The actual SPEC</h2>
<p>Read the full labeled document. It is the run’s SPEC, not a summary.</p>
<details><summary>Open the full SPEC.md</summary><pre>__SPEC__</pre></details>
<p class="small"><a href="SPEC.md">Raw SPEC.md</a> · <a href="coverage.json">coverage.json</a> · <a href="qa.json">qa.json</a></p>
</section>
<section>
<h2>QA verdict</h2>
<p><span class="verdict">REJECT</span> <span class="small">gate verdict: any critical issue from a reviewer rejects.</span></p>
<p>__QA_REASON__</p>
<div class="two">__CARDS__</div>
<div class="note"><strong>Artifact check is green.</strong> <code>check.sh</code> verifies the source hash, 14 cues with no overlaps, 61 frame hashes, the gap-free frame manifest, the native-fps attestation, the exact coverage recompute and the provenance notes. Reviewer 1’s claim that the VTT uses <code>mm:ss</code> is contradicted by the captions (<code>00:00:02.780</code>) and by the check output. The second reviewer scored every axis 10/10. This page records the split; a human must resolve the disputed finding.</div>
<p class="small">Full reviewer output: <a href="qa.json">qa.json</a> · artifact: <a href="https://github.com/curtisboadum/video-to-agent-engine/tree/main/case-study-artifact">case-study-artifact</a> · check: <code>./case-study-artifact/check.sh</code>.</p>
</section>
<section class="two">
<div>
<h2>Notes and evidence</h2>
<p><a href="notes/reader-a.md">Reader A</a> · <a href="notes/reader-b-unavailable.md">Reader B failure</a> · <a href="notes/source-check.md">Direct source check</a> · <a href="notes/frames.json">61-frame manifest</a> · <a href="notes/native-coverage.json">native-fps coverage</a> · <a href="notes/frame-ocr.json">Key-frame OCR</a> · <a href="notes/contact.jpg">Contact sheet</a> · <a href="notes/manifest.txt">Full artifact manifest</a>.</p>
<p class="small">The full frame set and the artifact live in the repository’s <a href="https://github.com/curtisboadum/video-to-agent-engine/tree/main/case-study-artifact">case-study-artifact</a>.</p>
</div>
<div>
<h2>What this run does not prove</h2>
<ul>
<li>It is one 60.5 s synthetic demo, not a benchmark or a long-video stress test.</li>
<li>Reader B was unavailable; the SPEC is SINGLE SOURCE, not corroborated.</li>
<li>The QA gate is split; it is not a sign-off.</li>
<li>No real customer, consent, booking, CRM write, telephony or provider retention is shown or proven.</li>
<li>The UI state labels lag the audio; the 1.5 s mix is not a latency measurement.</li>
</ul>
</div>
</section>
<section class="dl">
<h2>Download the run</h2>
<p><a href="media/studio-demo.mp4">Source MP4</a> <a href="media/studio-demo.vtt">VTT</a> <a href="media/studio-demo-transcript.txt">Transcript</a> <a href="SPEC.md">SPEC.md</a> <a href="coverage.json">coverage.json</a> <a href="qa.json">qa.json</a> <a href="SHA256SUMS">SHA256SUMS</a></p>
<p class="small">No third-party player. The source is the SDR template demo; no customer call is used.</p>
</section>
<footer><div class="wrap" style="width:auto;margin:0"><p>MIT code · <a href="https://github.com/curtisboadum/video-to-agent-engine">video-to-agent-engine</a> · <a href="https://github.com/curtisboadum/sdr-voice-studio-demo">SDR template source</a></p><p>Synthetic prospect; actual agent. Reader B unavailable; QA split. No PASS claim.</p></div></footer>
</main>
</body>
</html>"""

    page = template.replace("__GAPS__", str(len(gaps)))
    page = page.replace("__EXHAUST__", str(len(exhaust)))
    page = page.replace("__NATIVE_COUNT__", str(n_cov.get("count")))
    page = page.replace("__NATIVE_FIRST__", "%.3f" % n_cov.get("first", 0.0))
    page = page.replace("__NATIVE_LAST__", "%.3f" % n_cov.get("last", 0.0))
    page = page.replace("__NATIVE_GAP__", "%.3f" % (n_cov.get("max_gap") or 0.0))
    page = page.replace("__REVIEW_COUNT__", str(review_count))
    page = page.replace("__SPEC__", html.escape(spec))
    page = page.replace("__QA_REASON__", html.escape(str(qa.get("reason") or "")))
    page = page.replace("__CARDS__", cards)
    (DOCS / "index.html").write_text(page)
    print("wrote docs/index.html")
    print("published files:", len(published), "+ SHA256SUMS")


if __name__ == "__main__":
    main()
