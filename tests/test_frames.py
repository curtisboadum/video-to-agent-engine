"""Tests for frames.py — deterministic, gap-free frame extraction.

The invariant this module owns:

    the union of [t_i, t_i + interval) over every extracted frame must equal
    [0, duration), with no hole wider than one frame interval.

Two rules make that invariant checkable instead of aspirational:

1. Timestamps are *measured* from ffmpeg's ``showinfo`` output, never inferred
   as ``i / fps``. An inferred timestamp is a guess about what ffmpeg did.
2. The ffmpeg command never seeks. ``-ss`` makes ffmpeg emit frames that it
   later discards, so ``showinfo`` lines stop mapping 1:1 onto written files
   and every timestamp after the seek is silently shifted. Seeking is the
   blind spot, so the command builder is asserted to never contain it.
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "skills" / "video-to-agent" / "scripts"),
)

import frames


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
        stats = frames.timeline_stats(times, self.DURATION, frames.choose_interval(times))
        assert stats["gaps"] == []
        assert stats["complete"] is True
        assert stats["first"] == 0.0
        assert stats["max_gap"] == pytest.approx(1 / 30.0, rel=1e-4)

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


class TestFilenames:
    def test_integer_second_names_match_the_published_artifact(self):
        assert frames.frame_filename(0, interval=1.0) == "frame_t00m00s.jpg"
        assert frames.frame_filename(23, interval=1.0) == "frame_t00m23s.jpg"
        assert frames.frame_filename(3661, interval=1.0) == "frame_t01h01m01s.jpg"

    def test_sub_second_names_keep_millisecond_precision(self):
        assert frames.frame_filename(0, interval=1 / 30.0) == "frame_t00m00s000.jpg"
        assert frames.frame_filename(1, interval=1 / 30.0) == "frame_t00m00s033.jpg"

    def test_a_non_integer_rate_never_misstates_the_second(self):
        # 1.2 s sampling: frame 1 is at 1.2 s, which is not "01s".
        assert frames.frame_filename(1, 1.2) == "frame_t00m01s200.jpg"

    def test_names_sort_in_timeline_order(self):
        names = [frames.frame_filename(i, interval=1 / 30.0) for i in range(90)]
        assert names == sorted(names)


class TestVerifyManifest:
    def _manifest(self):
        return {
            "schema": 1,
            "source": {"path": "in.mp4", "duration": 3.0},
            "extraction": {"fps": "native", "frame_interval": 0.5},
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

    def test_budget_refusal_happens_before_any_decode(self, tmp_path):
        clip = self._clip(tmp_path)
        out = tmp_path / "frames2"
        with pytest.raises(SystemExit):
            frames.extract(clip, out, fps="native", max_frames=3, quality=5)
        assert not out.exists() or not list(out.glob("*.jpg"))
