"""Tests for frames.py — deterministic, gap-free frame extraction.

The invariant this module owns:

    every instant of the picture is represented by an extracted frame.

Native extraction proves it by keeping every decoded frame and matching the
container's count; sampled extraction proves it by keeping every step within
one interval of the declared rate. The two are asserted separately, because a
single rule cannot be both strict enough to catch dropped frames and loose
enough to accept a legitimately held one.

Two rules make that invariant checkable instead of aspirational:

1. Timestamps are *measured* from ffmpeg's ``showinfo`` output, never inferred
   as ``i / fps``. An inferred timestamp is a guess about what ffmpeg did.
2. The ffmpeg command never seeks. ``-ss`` makes ffmpeg emit frames that it
   later discards, so ``showinfo`` lines stop mapping 1:1 onto written files
   and every timestamp after the seek is silently shifted. Seeking is the
   blind spot, so the command builder is asserted to never contain it.
"""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "skills" / "video-to-agent" / "scripts"),
)

import frames
import coverage as coverage_tools


class TestParseShowinfo:
    def test_reads_every_pts_in_order(self):
        log = (
            "[Parsed_showinfo_0] n:   0 pts:      0 pts_time:0\n"
            "[Parsed_showinfo_0] n:   1 pts:    512 pts_time:0.0333333\n"
            "[Parsed_showinfo_0] n:   2 pts:   1024 pts_time:0.0666667\n"
        )
        assert frames.parse_showinfo_pts(log) == [0.0, 0.0333333, 0.0666667]

    def test_ignores_lines_without_pts(self):
        log = (
            "Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'in.mp4':\n"
            "[Parsed_showinfo_0] n:   0 pts_time:1.5\n"
            "Stream mapping:\n"
        )
        assert frames.parse_showinfo_pts(log) == [1.5]

    def test_empty_log_yields_empty_list(self):
        assert frames.parse_showinfo_pts("") == []


class TestChooseInterval:
    def test_constant_rate(self):
        times = [i / 30.0 for i in range(60)]
        assert frames.choose_interval(times) == pytest.approx(1 / 30.0, rel=1e-6)

    def test_one_fps(self):
        times = [float(i) for i in range(61)]
        assert frames.choose_interval(times) == pytest.approx(1.0, rel=1e-6)

    def test_survives_a_single_duplicate_frame(self):
        times = [0.0, 0.04, 0.04, 0.08, 0.12]
        assert frames.choose_interval(times) == pytest.approx(0.04, rel=1e-3)

    def test_fewer_than_two_frames_raises(self):
        with pytest.raises(ValueError):
            frames.choose_interval([0.0])


class TestTimelineStats:
    DURATION = 60.5

    def test_native_one_thirtieth_has_no_gaps(self):
        times = [i / 30.0 for i in range(1815)]
        stats = frames.timeline_stats(
            times, self.DURATION, frames.choose_interval(times), contiguous=True
        )
        assert stats["gaps"] == []
        assert stats["complete"] is True
        assert stats["first"] == 0.0
        assert stats["max_gap"] == pytest.approx(1 / 30.0, rel=1e-4)
        assert "sampled" not in stats

    def test_sampled_stats_are_marked_sampled(self):
        # `complete` means the chosen timeline has no holes. It must never be
        # read as "every decoded frame was kept": the sampled marker makes the
        # difference machine-readable instead of relying on the summary line.
        times = [float(i) for i in range(61)]
        stats = frames.timeline_stats(times, self.DURATION, 1.0, contiguous=False)
        assert stats["complete"] is True
        assert stats["sampled"] is True

    def test_one_fps_covers_a_partial_final_second(self):
        # 61 frames at 0..60 on a 60.5 s clip: frame 60 represents [60.0, 61.0),
        # which contains the tail. A frame is a representative of the interval
        # that starts at its timestamp, not an instant with a +/- tolerance.
        times = [float(i) for i in range(61)]
        stats = frames.timeline_stats(times, self.DURATION, 1.0)
        assert stats["gaps"] == []
        assert stats["complete"] is True

    def test_hole_wider_than_one_interval_plus_tolerance_is_a_gap(self):
        # The tolerance must be small enough that a 1.4-interval hole is not
        # excused; otherwise "no hole wider than one interval" is false.
        times = [0.0, 1.4, 2.8, 4.2]
        stats = frames.timeline_stats(times, 5.6, 1.4)
        assert stats["gaps"] == []
        # 0.0 covers [0.0, 1.4); 1.6 covers [1.6, 3.0). The hole is 0.2 s.
        loose = frames.timeline_stats([0.0, 1.6], 3.0, 1.4)
        assert loose["gaps"] == [{"start": 1.4, "end": 1.6}]
        assert loose["complete"] is False

    def test_missing_middle_second_is_a_gap(self):
        times = [float(i) for i in range(61) if i != 30]
        stats = frames.timeline_stats(times, self.DURATION, 1.0)
        assert stats["complete"] is False
        # frame 29 covers [29,30); frame 31 covers [31,32). The hole is [30,31).
        assert stats["gaps"] == [{"start": 30.0, "end": 31.0}]

    def test_missing_tail_is_a_gap(self):
        times = [float(i) for i in range(0, 50)]
        stats = frames.timeline_stats(times, self.DURATION, 1.0)
        assert stats["complete"] is False
        # frame 49 covers [49,50); nothing covers [50,60.5).
        assert stats["gaps"][-1] == {"start": 50.0, "end": 60.5}

    def test_late_first_frame_is_a_gap(self):
        times = [float(i) for i in range(5, 61)]
        stats = frames.timeline_stats(times, self.DURATION, 1.0)
        assert stats["complete"] is False
        assert stats["gaps"][0] == {"start": 0.0, "end": 5.0}

    def test_short_clip_still_needs_the_tail(self):
        # This is the bug the old 5 s tolerance hid: 0..2 on a 10 s clip is a
        # 7 s hole, and a tolerance-based audit still called it covered.
        stats = frames.timeline_stats([0.0, 1.0, 2.0], 10.0, 1.0)
        assert stats["complete"] is False
        assert stats["gaps"] == [{"start": 3.0, "end": 10.0}]

    def test_a_hold_is_not_a_blind_spot_when_every_frame_is_kept(self):
        # Variable-rate sources hold one frame for a while. The held frame is
        # what the viewer sees, so it is not a gap; calling it one would make
        # the tool cry wolf on every slideshow and screen recording.
        times = [0.0, 0.5, 1.0, 1.8, 2.6]
        stats = frames.timeline_stats(times, 2.6, 0.5, contiguous=True)
        assert stats["gaps"] == []
        assert stats["complete"] is True
        assert stats["max_gap"] == pytest.approx(0.8)

    def test_the_same_hold_is_a_gap_when_frames_were_sampled(self):
        # Sampled extraction drops frames on purpose, so a step wider than the
        # declared interval means the sampling was coarser than advertised.
        times = [0.0, 0.5, 1.0, 1.8, 2.6]
        stats = frames.timeline_stats(times, 2.6, 0.5, contiguous=False)
        assert stats["complete"] is False
        # Two coarser-than-declared steps, so two holes: 1.0 covers to 1.5 and
        # 1.8 covers to 2.3.
        assert stats["gaps"] == [
            {"start": 1.5, "end": 1.8},
            {"start": 2.3, "end": 2.6},
        ]

    def test_native_still_flags_a_late_first_frame(self):
        stats = frames.timeline_stats([1.0, 1.5], 1.5, 0.5, contiguous=True)
        assert stats["complete"] is False
        assert stats["gaps"] == [{"start": 0.0, "end": 1.0}]


class TestBudget:
    def test_under_budget_is_allowed(self):
        frames.check_budget(61, 100)

    def test_no_cap_means_no_limit(self):
        frames.check_budget(1815, None)

    def test_over_budget_refuses_instead_of_truncating(self):
        # Truncating at max_frames is what silently dropped the tail of long
        # videos. Refusing is the only safe behaviour.
        with pytest.raises(SystemExit) as exc:
            frames.check_budget(1815, 100)
        message = str(exc.value)
        assert "1815" in message
        assert "100" in message
        assert "--fps" in message


class TestFfmpegCommand:
    def test_native_uses_no_rate_filter(self):
        cmd = frames.build_ffmpeg_command(
            "in.mp4", Path("out"), fps="native", quality=2
        )
        joined = " ".join(cmd)
        assert "fps=" not in joined
        assert "showinfo" in joined
        assert "-fps_mode" in joined and "passthrough" in joined

    def test_budgeted_uses_a_rate_filter(self):
        cmd = frames.build_ffmpeg_command(
            "in.mp4", Path("out"), fps=1, quality=2
        )
        assert "fps=1" in " ".join(cmd)

    def test_never_seeks(self):
        for fps in ("native", 1, 2.5):
            cmd = frames.build_ffmpeg_command(
                "in.mp4", Path("out"), fps=fps, quality=2
            )
            assert "-ss" not in cmd, "seeking breaks the showinfo<->file mapping"
            assert "-t" not in cmd
            assert "-to" not in cmd

    def test_preserves_every_frame_before_passthrough(self):
        cmd = frames.build_ffmpeg_command("in.mp4", Path("out"), fps="native", quality=2)
        # showinfo must sit before the encoder so it sees exactly what is written.
        assert cmd.index("-vf") < cmd.index("-fps_mode")

    def test_max_width_filter_names_every_option(self):
        # ffmpeg 9 rejects a bare "-2" as a height, while older builds accept
        # it. A behavioural test therefore cannot pin this everywhere, so the
        # command itself is checked: every scale option must be named.
        cmd = frames.build_ffmpeg_command(
            "in.mp4", Path("out"), fps="native", quality=2, max_width=640
        )
        vf = cmd[cmd.index("-vf") + 1]
        # "min(640,iw)" contains a comma, so this is a substring check rather
        # than a filter-graph split.
        assert "scale=w='min(640,iw)':h=-2:" in vf

    def test_decodes_the_stream_that_probe_measured(self):
        # probe asks ffprobe for v:0; without an explicit map ffmpeg picks the
        # "best" video stream by disposition. On a file with two default video
        # streams those differ, and the count would describe one stream while
        # the frames came from another.
        cmd = frames.build_ffmpeg_command("in.mp4", Path("out"), fps="native", quality=2)
        assert "-map" in cmd
        assert cmd[cmd.index("-map") + 1] == "0:v:0"


class TestFilenames:
    def test_integer_second_names_match_the_published_artifact(self):
        assert frames.frame_filename(0.0, interval=1.0) == "frame_t00m00s.jpg"
        assert frames.frame_filename(23.0, interval=1.0) == "frame_t00m23s.jpg"
        assert frames.frame_filename(3661.0, interval=1.0) == "frame_t01h01m01s.jpg"

    def test_sub_second_names_keep_millisecond_precision(self):
        assert frames.frame_filename(0.0, interval=1 / 30.0) == "frame_t00m00s000.jpg"
        assert frames.frame_filename(1 / 30.0, interval=1 / 30.0) == "frame_t00m00s033.jpg"

    def test_a_non_integer_rate_never_misstates_the_second(self):
        # 1.2 s sampling: the second frame is at 1.2 s, which is not "01s".
        assert frames.frame_filename(1.2, 1.2) == "frame_t00m01s200.jpg"

    def test_names_sort_in_timeline_order(self):
        names = [frames.frame_filename(i / 30.0, interval=1 / 30.0) for i in range(90)]
        assert names == sorted(names)

    def test_a_variable_rate_name_uses_the_measured_time(self):
        # On a variable-rate source index*interval drifts away from reality, so
        # the name must come from the timestamp ffmpeg actually reported.
        drift = 100 * 0.041667      # 4.1667 s, what an index-derived name would say
        measured = 4.1              # what this frame was actually shown at
        assert frames.frame_filename(measured, 0.041667) == "frame_t00m04s100.jpg"
        assert frames.frame_filename(drift, 0.041667) == "frame_t00m04s167.jpg"


class TestVerifyManifest:
    def _manifest(self):
        return {
            "schema": 1,
            "source": {"path": "in.mp4", "duration": 3.0},
            "extraction": {"fps": 2, "frame_interval": 0.5},
            "frames": [
                {"index": 0, "time": 0.0, "file": "frame_t00m00s000.jpg"},
                {"index": 1, "time": 0.5, "file": "frame_t00m00s500.jpg"},
                {"index": 2, "time": 1.0, "file": "frame_t00m01s000.jpg"},
                {"index": 3, "time": 1.5, "file": "frame_t00m01s500.jpg"},
                {"index": 4, "time": 2.0, "file": "frame_t00m02s000.jpg"},
                {"index": 5, "time": 2.5, "file": "frame_t00m02s500.jpg"},
            ],
        }

    def test_valid_manifest_has_no_problems(self):
        assert frames.verify_manifest(self._manifest()) == []

    def test_detects_a_missing_frame(self):
        manifest = self._manifest()
        manifest["frames"].pop(2)
        problems = frames.verify_manifest(manifest)
        assert any("gap" in p.lower() for p in problems)

    def test_detects_non_monotonic_times(self):
        manifest = self._manifest()
        manifest["frames"][2]["time"] = 0.25
        problems = frames.verify_manifest(manifest)
        assert any("monotonic" in p.lower() for p in problems)

    def test_detects_bad_index_sequence(self):
        manifest = self._manifest()
        manifest["frames"][3]["index"] = 9
        problems = frames.verify_manifest(manifest)
        assert any("index" in p.lower() for p in problems)

    def test_detects_missing_file(self):
        manifest = self._manifest()
        manifest["frames"][1]["file"] = ""
        problems = frames.verify_manifest(manifest)
        assert any("file" in p.lower() for p in problems)

    def test_detects_empty_frame_list(self):
        manifest = self._manifest()
        manifest["frames"] = []
        problems = frames.verify_manifest(manifest)
        assert any("no frames" in p.lower() for p in problems)


class TestNativeManifest:
    """Native manifests are held to the frame count, not to a step width."""

    def _manifest(self):
        return {
            "schema": 1,
            "source": {
                "path": "in.mp4",
                "duration": 2.0,
                "declared_frame_count": 5,
            },
            "extraction": {"fps": "native", "frame_interval": 0.5},
            "frames": [
                {"index": 0, "time": 0.0, "file": "frame_t00m00s000.jpg"},
                {"index": 1, "time": 0.5, "file": "frame_t00m00s500.jpg"},
                {"index": 2, "time": 1.0, "file": "frame_t00m01s000.jpg"},
                {"index": 3, "time": 1.8, "file": "frame_t00m01s800.jpg"},
                {"index": 4, "time": 1.95, "file": "frame_t00m01s950.jpg"},
            ],
        }

    def test_a_long_hold_is_accepted(self):
        assert frames.verify_manifest(self._manifest()) == []

    def test_a_dropped_frame_is_refused(self):
        manifest = self._manifest()
        manifest["frames"].pop(2)
        problems = frames.verify_manifest(manifest)
        assert any("dropped" in p for p in problems)

    def test_a_short_sequence_with_a_clean_index_run_is_still_refused(self):
        # Indices are 0..4 and the times are contiguous, so nothing but the
        # count reveals that a frame is missing. This is the check that proves
        # "every decoded frame was kept", so it needs its own case.
        manifest = self._manifest()
        manifest["source"]["declared_frame_count"] = 6
        problems = frames.verify_manifest(manifest)
        assert any("dropped" in p for p in problems)

    def test_a_native_manifest_without_a_declared_count_is_refused(self):
        # Without the source's own frame count there is nothing to compare
        # against, so "every frame was kept" would be an assertion, not a check.
        manifest = self._manifest()
        del manifest["source"]["declared_frame_count"]
        problems = frames.verify_manifest(manifest)
        assert any("declared_frame_count" in p for p in problems)


class TestReviewFindings:
    """Regressions for defects an independent review found."""

    def test_parser_ignores_a_file_name_that_looks_like_a_timestamp(self):
        # ffmpeg echoes the input name in its banner. A looser pattern reads
        # that name as an extra frame and shifts every timestamp by one.
        log = (
            "Input #0, mov, from 'valid pts_time:17.mp4':\n"
            "[Parsed_showinfo_0] n:   0 pts_time:0.0\n"
            "[Parsed_showinfo_0] n:   1 pts_time:0.04\n"
        )
        assert frames.parse_showinfo_pts(log) == [0.0, 0.04]

    def test_parser_reads_signed_and_exponential_timestamps(self):
        # A 1/90000 time base writes 2.5e-05, and a stream can start negative.
        log = (
            "[Parsed_showinfo_0] n:   0 pts_time:-0.04\n"
            "[Parsed_showinfo_0] n:   1 pts_time:2.5e-05\n"
        )
        assert frames.parse_showinfo_pts(log) == [-0.04, 2.5e-05]

    def test_decoder_errors_are_noticed(self):
        log = (
            "[h264 @ 0x1] corrupt decoded frame in stream 0\n"
            "[Parsed_showinfo_0] n:   0 pts_time:0.0\n"
        )
        assert frames.find_decoder_errors(log)

    def test_duplicate_file_names_are_refused(self):
        # Every entry pointing at one image would satisfy existence and even a
        # hash, while representing a whole sequence with a single frame.
        manifest = {
            "schema": 1,
            "source": {"path": "in.mp4", "duration": 2.0, "declared_frame_count": 2},
            "extraction": {"fps": "native", "frame_interval": 1.0},
            "frames": [
                {"index": 0, "time": 0.0, "file": "frame_t00m00s.jpg"},
                {"index": 1, "time": 1.0, "file": "frame_t00m00s.jpg"},
            ],
        }
        problems = frames.verify_manifest(manifest)
        assert any("reuses" in p for p in problems)

    def test_non_finite_timestamps_are_refused(self):
        manifest = {
            "schema": 1,
            "source": {"path": "in.mp4", "duration": 2.0, "declared_frame_count": 2},
            "extraction": {"fps": "native", "frame_interval": 1.0},
            "frames": [
                {"index": 0, "time": 0.0, "file": "a.jpg"},
                {"index": 1, "time": float("nan"), "file": "b.jpg"},
            ],
        }
        problems = frames.verify_manifest(manifest)
        assert any("non-finite" in p for p in problems)

    def test_numbered_frames_sort_numerically_not_lexically(self, tmp_path):
        # ffmpeg pads to six digits, so "frame_1000000.jpg" sorts before
        # "frame_999998.jpg" as text and would pair timestamps with wrong images.
        for number in (1000000, 999998, 999999):
            (tmp_path / ("frame_%06d.jpg" % number)).write_bytes(b"x")
        names = [path.name for path in frames._numbered_frames(tmp_path)]
        assert names == [
            "frame_999998.jpg",
            "frame_999999.jpg",
            "frame_1000000.jpg",
        ]


# CI sets REQUIRE_FFMPEG=1 so a missing binary fails the job instead of quietly
# skipping the only tests that exercise the real decoder.
if os.environ.get("REQUIRE_FFMPEG") == "1" and frames.shutil.which("ffmpeg") is None:
    raise RuntimeError("REQUIRE_FFMPEG=1 but ffmpeg is not on PATH")


@pytest.mark.skipif(frames.shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
class TestIntegration:
    """End-to-end against a generated clip. No media is committed to the repo."""

    def _clip(self, tmp_path, seconds=2, rate=10):
        path = tmp_path / "clip.mp4"
        frames.subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc=size=160x120:rate=%d" % rate,
                "-t", str(seconds), "-pix_fmt", "yuv420p", str(path),
            ],
            check=True,
        )
        return path

    def test_native_extraction_is_gap_free_and_starts_at_zero(self, tmp_path):
        clip = self._clip(tmp_path)
        out = tmp_path / "frames"
        manifest = frames.extract(clip, out, fps="native", quality=5)

        assert manifest["frames"][0]["time"] == 0.0
        assert manifest["frame_count"] == 20  # 2 s at 10 fps
        assert manifest["coverage"]["gaps"] == []
        assert manifest["coverage"]["complete"] is True
        assert len(list(out.glob("*.jpg"))) == 20

    def test_verify_passes_on_real_output_and_fails_when_a_frame_is_removed(self, tmp_path):
        clip = self._clip(tmp_path)
        out = tmp_path / "frames"
        manifest = frames.extract(clip, out, fps="native", quality=5)
        path = tmp_path / "frames.json"
        frames.write_manifest(manifest, path)

        assert frames.verify_file(path, check_files=True) == []

        sorted(out.glob("*.jpg"))[7].unlink()
        problems = frames.verify_file(path, check_files=True)
        assert any("missing" in p.lower() for p in problems)

    def test_one_fps_mode_covers_the_whole_clip(self, tmp_path):
        clip = self._clip(tmp_path, seconds=2, rate=10)
        out = tmp_path / "frames1"
        manifest = frames.extract(clip, out, fps=1, quality=5)
        assert manifest["frame_count"] == 2
        assert manifest["coverage"]["complete"] is True
        assert manifest["coverage"]["sampled"] is True

    def test_native_manifest_is_not_marked_sampled(self, tmp_path):
        clip = self._clip(tmp_path, seconds=2, rate=10)
        manifest = frames.extract(clip, tmp_path / "frames-native", fps="native", quality=5)
        assert "sampled" not in manifest["coverage"]

    @pytest.mark.parametrize("fps", [0, -1, float("nan"), float("inf")])
    def test_extract_rejects_a_non_positive_or_non_finite_rate(self, tmp_path, fps):
        clip = self._clip(tmp_path, seconds=1, rate=10)
        with pytest.raises(SystemExit, match="positive finite"):
            frames.extract(clip, tmp_path / "bad-rate", fps=fps, quality=5)

    def test_budget_refusal_happens_before_any_decode(self, tmp_path):
        clip = self._clip(tmp_path)
        out = tmp_path / "frames2"
        with pytest.raises(SystemExit, match="over --max-frames"):
            frames.extract(clip, out, fps="native", max_frames=3, quality=5)
        assert not out.exists() or not list(out.glob("*.jpg"))

    def _clip_with_hold(self, tmp_path, rate=10, seconds=4, hold=(1.0, 2.5)):
        """A constant-rate clip with a range of frames dropped outright.

        Packets keep their original timestamps, so the last frame before the
        hole is displayed for the whole hole: a real, measurable hold.
        """
        path = tmp_path / "hold.mp4"
        frames.subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc=size=160x120:rate=%d" % rate,
                "-t", str(seconds),
                "-vf", "select='not(between(t,%.3f,%.3f))'" % hold,
                "-fps_mode", "passthrough",
                "-pix_fmt", "yuv420p", str(path),
            ],
            check=True,
        )
        return path

    def test_native_accepts_a_held_frame_as_coverage(self, tmp_path):
        clip = self._clip_with_hold(tmp_path)
        manifest = frames.extract(clip, tmp_path / "hold-frames", fps="native", quality=5)
        interval = manifest["extraction"]["frame_interval"]

        # The clip must really contain a hold, or this proves nothing: the
        # assertion below is what the old interval test wrongly flagged.
        assert manifest["coverage"]["max_gap"] > interval * 2
        assert manifest["coverage"]["gaps"] == []
        assert manifest["coverage"]["complete"] is True
        assert manifest["frame_count"] == manifest["source"]["declared_frame_count"]

    def test_decodes_the_same_stream_it_probed(self, tmp_path):
        path = tmp_path / "two.mp4"
        frames.subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=blue:s=64x48:r=10:d=2",
                "-f", "lavfi", "-i", "color=red:s=160x120:r=10:d=2",
                "-map", "0:v", "-map", "1:v", "-c:v", "libx264",
                "-disposition:v:0", "default", "-disposition:v:1", "default",
                str(path),
            ],
            check=True,
        )
        manifest = frames.extract(path, tmp_path / "two-frames", fps="native", quality=5)
        assert manifest["source"]["declared_frame_count"] == 20
        first = tmp_path / "two-frames" / manifest["frames"][0]["file"]
        probe = frames.subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=width,height",
             "-of", "csv=p=0", str(first)],
            capture_output=True, text=True,
        )
        # v:0 is the 64x48 blue stream; ffmpeg's own pick would have been v:1.
        assert probe.stdout.strip() == "64,48"

    def test_a_single_frame_source_refuses_cleanly(self, tmp_path):
        path = tmp_path / "one.mp4"
        frames.subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=red:s=64x48:r=10:d=1",
                "-frames:v", "1", "-pix_fmt", "yuv420p", str(path),
            ],
            check=True,
        )
        with pytest.raises(SystemExit) as exc:
            frames.extract(path, tmp_path / "one-frames", fps="native", quality=5)
        assert "single-frame" in str(exc.value)

    def test_a_failed_run_removes_the_previous_manifest(self, tmp_path):
        clip = self._clip(tmp_path)
        out = tmp_path / "rerun"
        manifest_path = tmp_path / "frames.json"
        assert frames.main([
            "extract", str(clip), "--out", str(out),
            "--manifest", str(manifest_path), "--quality", "5",
        ]) == 0
        assert manifest_path.exists()

        one = tmp_path / "one.mp4"
        frames.subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=red:s=64x48:r=10:d=1",
                "-frames:v", "1", "-pix_fmt", "yuv420p", str(one),
            ],
            check=True,
        )
        with pytest.raises(SystemExit):
            frames.main([
                "extract", str(one), "--out", str(out),
                "--manifest", str(manifest_path),
            ])
        # Stale evidence must not survive a failed run: it would still verify.
        assert not manifest_path.exists()

    def test_sampled_mode_reports_sampled_not_gap_free(self, tmp_path, capsys):
        # Sampling drops frames on purpose, so it cannot claim the picture is
        # covered. Only native extraction may print GAP-FREE.
        clip = self._clip(tmp_path, seconds=3, rate=10)
        assert frames.main([
            "extract", str(clip), "--out", str(tmp_path / "s"),
            "--fps", "1", "--quality", "5",
        ]) == 0
        printed = capsys.readouterr().out
        assert "SAMPLED" in printed
        assert "GAP-FREE" not in printed

    def test_a_budget_that_rounding_would_undershoot_is_still_enforced(self, tmp_path):
        # ceil(2.5 * 1) = 3 frames, so a budget of 2 must refuse rather than
        # write three and exit zero.
        clip = self._clip(tmp_path, seconds=2.5, rate=10)
        with pytest.raises(SystemExit):
            frames.extract(clip, tmp_path / "b", fps=1, max_frames=2, quality=5)

    def test_check_files_requires_a_hash_for_every_frame(self, tmp_path):
        (tmp_path / "frames").mkdir()
        (tmp_path / "frames" / "frame_t00m00s.jpg").write_bytes(b"not an image")
        manifest = {
            "schema": 1,
            "source": {"path": "in.mp4", "duration": 2.0, "declared_frame_count": 2},
            "extraction": {"fps": "native", "frame_interval": 1.0},
            "frames_dir": "frames",
            "frame_count": 2,
            "frames": [
                {"index": 0, "time": 0.0, "file": "frame_t00m00s.jpg"},
                {"index": 1, "time": 1.0, "file": "frame_t00m01s.jpg"},
            ],
        }
        path = tmp_path / "frames.json"
        path.write_text(json.dumps(manifest))
        problems = frames.verify_file(path, check_files=True)
        assert any("no valid sha256" in p for p in problems)

    def test_a_manifest_in_another_directory_finds_its_frames(self, tmp_path):
        clip = self._clip(tmp_path)
        out = tmp_path / "run" / "frames"
        manifest_path = tmp_path / "run" / "notes" / "frames.json"
        assert frames.main([
            "extract", str(clip), "--out", str(out),
            "--manifest", str(manifest_path), "--quality", "5",
        ]) == 0
        assert frames.verify_file(manifest_path, check_files=True) == []

    def test_a_manifest_inside_the_frame_directory_is_refused(self, tmp_path):
        clip = self._clip(tmp_path)
        with pytest.raises(SystemExit, match="--manifest must not point inside --out"):
            frames.main([
                "extract", str(clip), "--out", str(tmp_path / "o"),
                "--manifest", str(tmp_path / "o" / "frames.json"),
            ])

    def test_a_changed_frame_is_detected_even_at_the_same_size(self, tmp_path):
        # Deleting a frame is caught by the existence check. Editing one byte of
        # a frame keeps its size, so only the hash can notice.
        clip = self._clip(tmp_path)
        out = tmp_path / "frames"
        manifest = frames.extract(clip, out, fps="native", quality=5)
        path = tmp_path / "frames.json"
        frames.write_manifest(manifest, path, frames_dir=out)

        target = out / manifest["frames"][3]["file"]
        data = bytearray(target.read_bytes())
        data[100] ^= 0xFF
        target.write_bytes(bytes(data))

        problems = frames.verify_file(path, check_files=True)
        assert any("hash mismatch" in p for p in problems)

    def test_a_decode_error_refuses_the_extraction(self, tmp_path, monkeypatch):
        # A corrupt frame still produces a JPEG, so the file count alone would
        # certify it. The decoder's own complaint has to stop the run.
        clip = self._clip(tmp_path)
        real_run = frames.subprocess.run

        def fake_run(cmd, **kwargs):
            result = real_run(cmd, **kwargs)
            joined = " ".join(cmd) if isinstance(cmd, list) else str(cmd)
            if joined.startswith("ffmpeg") and "showinfo" in joined:
                return frames.subprocess.CompletedProcess(
                    cmd, 0, result.stdout,
                    (result.stderr or "")
                    + "\n[h264 @ 0x1] corrupt decoded frame in stream 0\n",
                )
            return result

        monkeypatch.setattr(frames.subprocess, "run", fake_run)
        with pytest.raises(SystemExit) as exc:
            frames.extract(clip, tmp_path / "bad", fps="native", quality=5)
        assert "not trustworthy evidence" in str(exc.value)

    def test_native_refuses_a_frame_count_mismatch(self, tmp_path, monkeypatch):
        clip = self._clip(tmp_path)
        real_probe = frames.probe

        def fake_probe(path, stream=0):
            info = real_probe(path, stream=stream)
            info["frame_count"] = info["frame_count"] + 1
            return info

        monkeypatch.setattr(frames, "probe", fake_probe)
        with pytest.raises(SystemExit) as exc:
            frames.extract(clip, tmp_path / "short", fps="native", quality=5)
        assert "declares" in str(exc.value)

    def test_max_width_produces_a_valid_downscaled_jpeg(self, tmp_path):
        # The scale filter is only exercised when --max-width is passed, so a
        # malformed filter string could ship untested. This decodes the output
        # and checks the real dimensions.
        clip = self._clip(tmp_path)  # 160x120
        manifest = frames.extract(
            clip, tmp_path / "narrow", fps="native", quality=5, max_width=80
        )
        first = tmp_path / "narrow" / manifest["frames"][0]["file"]
        probe = frames.subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=width,height",
             "-of", "csv=p=0", str(first)],
            capture_output=True, text=True,
        )
        assert probe.stdout.strip() == "80,60"

    def test_every_written_frame_is_a_distinct_image(self, tmp_path):
        # A stub that writes the same bytes for every frame would satisfy the
        # counts and the hashes. The images themselves have to differ.
        clip = self._clip(tmp_path, seconds=2, rate=10)
        manifest = frames.extract(clip, tmp_path / "distinct", fps="native", quality=5)
        hashes = [entry["sha256"] for entry in manifest["frames"]]
        assert len(set(hashes)) == len(hashes)

    def test_audio_only_tail_is_refused_unless_acknowledged(self, tmp_path):
        clip = tmp_path / "tail.mp4"
        frames.subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=2",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                "-pix_fmt", "yuv420p", "-c:v", "libx264",
                "-c:a", "aac", str(clip),
            ],
            check=True,
        )
        with pytest.raises(SystemExit) as exc:
            frames.extract(clip, tmp_path / "t1", fps="native", quality=5)
        assert "no picture" in str(exc.value)

        manifest = frames.extract(
            clip, tmp_path / "t2", fps="native", quality=5, allow_video_tail=True
        )
        assert manifest["coverage"]["video_tail"] > 1.0
        assert manifest["coverage"]["complete"] is True
        problems = frames.verify_manifest(manifest)
        assert problems == []


def test_coverage_probe_rejects_a_directory(tmp_path):
    # ffprobe would otherwise be handed a path that is not a local file, and a
    # path beginning with '-' could be parsed as an option. The guard is the
    # difference between a clean refusal and an option-injection surface.
    with pytest.raises(SystemExit, match="not a file"):
        coverage_tools.probe_duration(str(tmp_path))


def test_contract_does_not_call_the_one_fps_example_gap_free():
    text = (Path(__file__).resolve().parent.parent / "contracts" / "frames.md").read_text(
        encoding="utf-8"
    )
    section = text.split("## The one check", 1)[1].split("## Failure modes", 1)[0]
    expected = section.split("Expected", 1)[1].split("For the gap-free proof", 1)[0]
    assert "SAMPLED" in expected
    assert "GAP-FREE" not in expected
