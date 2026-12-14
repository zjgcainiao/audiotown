import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from audiotown.consts.audio.audio_folder_stats import AudioFolderStats
from audiotown.consts.audio.audio_format import AudioFormat
from audiotown.consts.audio.audio_record import AudioRecord
from audiotown.consts.audio.duplicate_group import DuplicateGroup
from audiotown.consts.lang.lang_map import map_language
from audiotown.consts.video.apple_compatibility import AppleCompatibility
from audiotown.consts.video.audio_stream_spec import AudioStreamSpec
from audiotown.consts.video.pixel_format_policy import PixelFormat
from audiotown.consts.video.policy_decision import (
    AudioStreamDecision,
    PolicyDecision,
    StreamDecision,
    VideoStreamDecision,
)
from audiotown.consts.video.subtitle_mode import SubtitleMode
from audiotown.consts.video.subtitle_stream_spec import SubtitleStreamSpec
from audiotown.consts.video.video_codec import VideoCodec
from audiotown.consts.video.video_container import VideoContainer
from audiotown.consts.video.video_duplicate_group import VideoDuplicateGroup
from audiotown.consts.video.video_encoder import VideoEncoder
from audiotown.consts.video.video_folder_stats import VideoFolderStats
from audiotown.consts.video.video_record import VideoRecord
from audiotown.consts.video.video_stream_spec import VideoStreamSpec
from audiotown.logger import SessionLogger
from audiotown.main import cli_runner
from audiotown.services.command_builder_service import CommandBuilderService
from audiotown.services.convert_service import ConvertService
from audiotown.services.probe_service import ProbeService
from audiotown.services.scan_service import ScanService
from audiotown.utils.duration_string import duration_string
from audiotown.utils.find_external_cover import find_external_cover
from audiotown.video.policies.avi import AVIPolicy
from audiotown.video.policies.mkv import MKVPolicy
from audiotown.video.policies.target_policy import AppleSafeMp4TargetPolicy


def _make_video_stream(**overrides) -> VideoStreamSpec:
    defaults = dict(
        codec_name="h264",
        codec_tag_string="avc1",
        width=1920,
        height=1080,
        pix_fmt=PixelFormat.YUV420P,
        profile="High",
        level=41,
        bit_rate=2_000_000,
        avg_frame_rate="24/1",
        r_frame_rate="24/1",
        duration_sec=10.0,
        lang="eng",
        color_primaries=None,
        color_transfer=None,
        color_space=None,
        color_range=None,
        chroma_location=None,
        sample_aspect_ratio="1:1",
        display_aspect_ratio="16:9",
        field_order="progressive",
        has_b_frame=2,
        view_ids_available=None,
        view_pos_available=None,
        coded_width=1920,
        coded_height=1080,
        stream_index=0,
        is_default=True,
        is_avc=True,
    )
    defaults.update(overrides)
    return VideoStreamSpec(**defaults)


def _make_audio_stream(**overrides) -> AudioStreamSpec:
    defaults = dict(
        codec_name="aac",
        sample_rate=48000,
        channels=2,
        bit_rate=192000,
        bits_per_sample=16,
        sample_fmt="fltp",
        channel_layout="stereo",
        dmix_mode=None,
        profile=None,
        codec_tag_string="mp4a",
        stream_index=1,
        is_default=True,
        lang="eng",
    )
    defaults.update(overrides)
    return AudioStreamSpec(**defaults)


class TestUtilsAndModels(unittest.TestCase):
    def test_duration_string_units(self):
        self.assertEqual(duration_string(0), "0.0 mins")
        self.assertEqual(duration_string(-5), "0.0 mins")
        self.assertEqual(duration_string(1800), "30.0 mins")
        self.assertEqual(duration_string(7200), "2.0 hours")
        self.assertEqual(duration_string(5 * 24 * 3600), "5.0 days")
        self.assertEqual(duration_string(2 * 365 * 24 * 3600), "2.0 years")

    def test_pixel_format_bit_depth_flags(self):
        self.assertTrue(PixelFormat.YUV420P.is_8bit)
        self.assertFalse(PixelFormat.YUV420P.is_10bit)
        self.assertTrue(PixelFormat.YUV420P10LE.is_10bit)
        self.assertFalse(PixelFormat.YUV420P10LE.is_8bit)
        self.assertTrue(PixelFormat.YUV420P12LE.is_12bit)
        self.assertFalse(PixelFormat.YUV420P12LE.is_16bit)
        self.assertTrue(PixelFormat.YUV420P16LE.is_16bit)
        self.assertFalse(PixelFormat.YUV420P16LE.is_12bit)

    def test_video_stream_vfr_and_widescreen(self):
        cfr_stream = _make_video_stream(r_frame_rate="30000/1001", avg_frame_rate="30000/1001")
        self.assertFalse(cfr_stream.is_vfr)

        near_cfr = _make_video_stream(r_frame_rate="24/1", avg_frame_rate="24000/1001")
        self.assertFalse(near_cfr.is_vfr)

        vfr_stream = _make_video_stream(r_frame_rate="60/1", avg_frame_rate="24000/1001")
        self.assertTrue(vfr_stream.is_vfr)

        # 4:3 SD should NOT be widescreen
        sd_4_3 = _make_video_stream(width=640, height=480)
        self.assertFalse(sd_4_3.is_widescreen)

        # 16:9 HD SHOULD be widescreen
        hd_16_9 = _make_video_stream(width=1920, height=1080)
        self.assertTrue(hd_16_9.is_widescreen)

    def test_video_container_from_suffix_exact(self):
        self.assertEqual(VideoContainer.from_suffix(".mp4"), VideoContainer.MP4)
        self.assertEqual(VideoContainer.from_suffix("mp4"), VideoContainer.MP4)
        self.assertEqual(VideoContainer.from_suffix(".rmvb"), VideoContainer.RMVB)
        self.assertIsNone(VideoContainer.from_suffix(".rmx"))
        self.assertIsNone(VideoContainer.from_suffix(".mp4.bak"))

        # Shared muxer group disambiguation via suffix
        self.assertEqual(
            VideoContainer.from_format_name("mov,mp4,m4a,3gp,3g2,mj2", suffix=".m4v"),
            VideoContainer.M4V,
        )
        self.assertEqual(
            VideoContainer.from_format_name("mov,mp4,m4a,3gp,3g2,mj2", suffix=".mov"),
            VideoContainer.MOV,
        )
        # Lying extension (.mp4 on a real Matroska file) still trusts ffprobe
        self.assertEqual(
            VideoContainer.from_format_name("matroska,webm", suffix=".mp4"),
            VideoContainer.MKV,
        )

    def test_video_languages_and_duplicate_waste_size_safety(self):
        rec = VideoRecord(
            file=Path("sample.mkv"),
            container_name=VideoContainer.MKV,
            video_streams=[_make_video_stream(lang="unknown")],
            audio_streams=[
                _make_audio_stream(lang="  und  "),
                _make_audio_stream(lang="en-US"),
            ],
        )
        self.assertEqual(rec.languages, {"eng"})

        vdg = VideoDuplicateGroup(
            key="sample",
            count=2,
            records=[
                VideoRecord(file=Path("a.mp4"), nb_streams=2, bit_rate=5000, size_bytes=None),
                VideoRecord(file=Path("b.mp4"), nb_streams=2, bit_rate=2000, size_bytes=None),
            ],
        )
        self.assertEqual(vdg.waste_size, 0)

    def test_video_record_apple_compatibility_transcode_vs_remux(self):
        # Compatible H.264/AAC in MP4 -> DIRECT_PLAY
        mp4_direct = VideoRecord(
            file=Path("movie.mp4"),
            container_name=VideoContainer.MP4,
            size_bytes=1000,
            duration_sec=10.0,
            video_streams=[_make_video_stream()],
            audio_streams=[_make_audio_stream()],
        )
        self.assertEqual(mp4_direct.apple_compatibility, AppleCompatibility.DIRECT_PLAY)

        # Compatible H.264/AAC in MKV -> NEEDS_REMUX
        mkv_remux = VideoRecord(
            file=Path("movie.mkv"),
            container_name=VideoContainer.MKV,
            size_bytes=1000,
            duration_sec=10.0,
            video_streams=[_make_video_stream()],
            audio_streams=[_make_audio_stream()],
        )
        self.assertEqual(mkv_remux.apple_compatibility, AppleCompatibility.NEEDS_REMUX)

        # Legacy MPEG-4 / AC3 in AVI -> NEEDS_TRANSCODE (not NEEDS_REMUX!)
        avi_transcode = VideoRecord(
            file=Path("legacy.avi"),
            container_name=VideoContainer.AVI,
            size_bytes=1000,
            duration_sec=10.0,
            video_streams=[_make_video_stream(codec_name="mpeg4")],
            audio_streams=[_make_audio_stream(codec_name="ac3")],
        )
        self.assertEqual(avi_transcode.apple_compatibility, AppleCompatibility.NEEDS_TRANSCODE)

        # Incompatible 10-bit H.264 in MP4 -> NEEDS_TRANSCODE (not NEEDS_REMUX!)
        mp4_10bit = VideoRecord(
            file=Path("anime.mp4"),
            container_name=VideoContainer.MP4,
            size_bytes=1000,
            duration_sec=10.0,
            video_streams=[_make_video_stream(pix_fmt=PixelFormat.YUV420P10LE)],
            audio_streams=[_make_audio_stream()],
        )
        self.assertEqual(mp4_10bit.apple_compatibility, AppleCompatibility.NEEDS_TRANSCODE)

    def test_audio_record_storage_inefficient_and_language_and_cover(self):
        normal_wav = AudioRecord(
            file_path=Path("/Users/test/music/song.wav"),
            audio_format=AudioFormat.WAV,
            bits_per_sample=16,
            sample_rate_hz=44100,
        )
        self.assertFalse(normal_wav.is_storage_inefficient())

        huge_wav = AudioRecord(
            file_path=Path("/Users/test/music/hi.wav"),
            audio_format=AudioFormat.WAV24,
            bits_per_sample=32,
            sample_rate_hz=48000,
        )
        self.assertTrue(huge_wav.is_storage_inefficient())

        ultra_sr_wav = AudioRecord(
            file_path=Path("/Users/test/music/ultra.wav"),
            audio_format=AudioFormat.WAV24,
            bits_per_sample=24,
            sample_rate_hz=384000,
        )
        self.assertTrue(ultra_sr_wav.is_storage_inefficient())

        # Language detection should NOT be polluted by Latin file paths or dict keys
        cjk_song = AudioRecord(
            file_path=Path("/Users/stephenwang/Music/track01.flac"),
            audio_format=AudioFormat.FLAC,
            title="青花瓷",
            artist="周杰伦",
            raw_tags={"title": "青花瓷", "artist": "周杰伦"},
        )
        self.assertEqual(cjk_song.detected_primary_language_name, "Chinese")

        # find_external_cover should reject non-directories cleanly
        with tempfile.TemporaryDirectory() as tmp:
            non_dir = Path(tmp) / "not_a_dir.flac"
            non_dir.write_bytes(b"fake")
            self.assertIsNone(find_external_cover(non_dir))
            self.assertIsNone(normal_wav.find_external_cover_art(non_dir))

    def test_audio_folder_stats_duplicates_and_genre(self):
        stats = AudioFolderStats(folder_path=Path("/tmp"))
        # Two untagged files with DIFFERENT stems must NOT collapse into the same duplicate group
        rec1 = AudioRecord(
            file_path=Path("/tmp/alpha_song.flac"),
            audio_format=AudioFormat.FLAC,
            size_bytes=10_000,
            duration_sec=180.0,
            fingerprint="_",
            genre=None,
        )
        rec2 = AudioRecord(
            file_path=Path("/tmp/beta_song.flac"),
            audio_format=AudioFormat.FLAC,
            size_bytes=12_000,
            duration_sec=200.0,
            fingerprint="_",
            genre=None,
        )
        stats.add(rec1)
        stats.add(rec2)

        self.assertNotIn("None", stats.by_genre)
        self.assertEqual(len(stats.by_genre), 0)
        dup_groups = [g for g in stats.by_fingerprint.values() if g.count > 1]
        self.assertEqual(len(dup_groups), 0)

        # DuplicateGroup.waste_size tolerates None audio_format and None size_bytes
        dg = DuplicateGroup(
            key="test",
            count=2,
            records=[
                AudioRecord(file_path=Path("a.flac"), audio_format=None, size_bytes=None),
                AudioRecord(file_path=Path("b.mp3"), audio_format=AudioFormat.MP3, size_bytes=500),
            ],
        )
        self.assertGreaterEqual(dg.waste_size, 0)

    def test_video_folder_stats_errors_excludes_none(self):
        vstats = VideoFolderStats(folder_path=Path("/tmp"))
        vstats.add_video(
            VideoRecord(
                file=Path("/tmp/ok.mp4"),
                container_name=VideoContainer.MP4,
                size_bytes=500,
                duration_sec=5.0,
                video_streams=[_make_video_stream()],
                audio_streams=[_make_audio_stream()],
                is_readable=True,
                error=None,
            )
        )
        self.assertEqual(vstats.errors, [])

    def test_lang_map_locale_codes(self):
        self.assertEqual(map_language("en-US"), "eng")
        self.assertEqual(map_language("zh-CN"), "zho")
        self.assertEqual(map_language("ja-JP"), "jpn")
        self.assertIsNone(map_language(None))


class TestPoliciesAndCommandBuilder(unittest.TestCase):
    def test_mkv_ac3_and_english_preference_command(self):
        video_rec = VideoRecord(
            file=Path("/tmp/movie.mkv"),
            container_name=VideoContainer.MKV,
            size_bytes=1_000_000,
            duration_sec=60.0,
            video_streams=[_make_video_stream(stream_index=0)],
            audio_streams=[
                _make_audio_stream(stream_index=1, codec_name="ac3", lang="jpn", is_default=True),
                _make_audio_stream(stream_index=2, codec_name="dts", lang="eng", is_default=False),
            ],
            subtitle_streams=[
                SubtitleStreamSpec(stream_index=3, codec_name="subrip", lang="eng", is_default=False),
                SubtitleStreamSpec(stream_index=4, codec_name="hdmv_pgs_subtitle", lang="eng"),
            ],
        )
        decision = PolicyDecision()
        MKVPolicy().apply(video_rec, decision)
        AppleSafeMp4TargetPolicy().apply(video_rec, decision)

        # AC3 and DTS must be transcoded to AAC, NOT dropped!
        self.assertEqual(len(decision.audio_stream_decisions), 2)
        for ad in decision.audio_stream_decisions:
            self.assertEqual(ad.mode, StreamDecision.TRANSCODE)
            self.assertEqual(ad.audio_format, AudioFormat.AAC)

        cmd = CommandBuilderService("ffmpeg").build(video_rec, Path("/tmp/out.mp4"), decision)
        self.assertIn("-c:a:0", cmd)
        self.assertIn("aac", cmd)
        self.assertIn("-c:a:1", cmd)
        # English audio is index 1 -> marked default
        self.assertIn("-disposition:a:1", cmd)
        idx = cmd.index("-disposition:a:1")
        self.assertEqual(cmd[idx + 1], "default")
        # Compatible text subtitle mapped as mov_text; bitmap PGS subtitle excluded
        self.assertIn("0:3", cmd)
        self.assertNotIn("0:4", cmd)
        self.assertIn("mov_text", cmd)
        self.assertEqual(cmd[-1], "/tmp/out.mp4")

    def test_dropped_streams_are_not_mapped(self):
        video_rec = VideoRecord(
            file=Path("/tmp/movie.avi"),
            container_name=VideoContainer.AVI,
            video_streams=[_make_video_stream(stream_index=0, codec_name="mpeg4")],
            audio_streams=[_make_audio_stream(stream_index=1, codec_name=None)],
        )
        decision = PolicyDecision()
        AVIPolicy().apply(video_rec, decision)
        AppleSafeMp4TargetPolicy().apply(video_rec, decision)

        cmd = CommandBuilderService("ffmpeg").build(video_rec, Path("/tmp/out.mp4"), decision)
        self.assertNotIn("0:1", cmd)
        self.assertEqual(cmd[-1], "/tmp/out.mp4")


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"),
    "ffmpeg and ffprobe required for end-to-end tests",
)
class TestEndToEndWithFFmpeg(unittest.TestCase):
    def setUp(self):
        self.ffmpeg = shutil.which("ffmpeg")
        self.ffprobe = shutil.which("ffprobe")
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _gen_flac(self, path: Path, title: str = "Test Track", artist: str = "Test Artist", genre: str | None = "Rock"):
        cmd = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-metadata", f"title={title}",
            "-metadata", f"artist={artist}",
            "-metadata", "album=Test Album",
            "-metadata", "track=1",
        ]
        if genre:
            cmd.extend(["-metadata", f"genre={genre}"])
        cmd.append(str(path))
        subprocess.run(cmd, check=True)

    def _gen_avi(self, path: Path):
        cmd = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=24",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-c:v", "mpeg4", "-c:a", "mp2",
            str(path),
        ]
        subprocess.run(cmd, check=True)

    def test_scan_ignores_directories_with_media_suffix(self):
        fake_dir = self.root / "weird.flac"
        fake_dir.mkdir()
        real_flac = self.root / "real.flac"
        self._gen_flac(real_flac)

        scan = ScanService(ProbeService(self.ffprobe))
        found = list(scan.get_audio_files(self.root))
        self.assertEqual(found, [real_flac])

    def test_audio_convert_dry_run_creates_nothing_then_real_convert_succeeds(self):
        flac_file = self.root / "song.flac"
        self._gen_flac(flac_file)
        runner = CliRunner()

        # 1. Dry-run must NOT create audiotown_export directory
        res_dry = runner.invoke(cli_runner, ["convert", str(self.root), "--dry-run"])
        self.assertEqual(res_dry.exit_code, 0, msg=res_dry.output)
        self.assertFalse((self.root / "audiotown_export").exists())

        # 2. Real conversion to ALAC without artwork must succeed and be readable by ffprobe
        res_alac = runner.invoke(
            cli_runner,
            ["convert", str(self.root), "--codec=alac", f"--report-path={self.root}"],
        )
        self.assertEqual(res_alac.exit_code, 0, msg=res_alac.output)
        out_m4a = self.root / "audiotown_export" / "song.m4a"
        self.assertTrue(out_m4a.exists())

        probed = ProbeService(self.ffprobe).probe_audio(out_m4a)
        self.assertIsNotNone(probed)
        self.assertTrue(probed.is_readable)
        self.assertEqual(probed.audio_format, AudioFormat.ALAC)
        self.assertEqual(probed.track, "1")

        # Verify convert report and session log
        report_dir = self.root / "audiotown_report" / "convert"
        self.assertTrue((report_dir / "convert.json").exists())
        run_log = (report_dir / "run.log").read_text(encoding="utf-8")
        self.assertIn("Audiotown CLI Starting", run_log)

    def test_video_convert_dry_run_and_real_avi_to_mp4(self):
        avi_file = self.root / "clip.avi"
        self._gen_avi(avi_file)
        runner = CliRunner()

        # 1. Video dry-run must NOT create audiotown_export or MP4 file
        res_dry = runner.invoke(cli_runner, ["convert", str(self.root), "--to-video=mp4", "--dry-run"])
        self.assertEqual(res_dry.exit_code, 0, msg=res_dry.output)
        self.assertFalse((self.root / "audiotown_export").exists())

        # 2. Real AVI -> MP4 conversion succeeds and produces playable video+audio
        res_vid = runner.invoke(cli_runner, ["convert", str(self.root), "--to-video=mp4"])
        self.assertEqual(res_vid.exit_code, 0, msg=res_vid.output)
        out_mp4 = self.root / "audiotown_export" / "clip.mp4"
        self.assertTrue(out_mp4.exists())

        probed = ProbeService(self.ffprobe).probe_video(out_mp4)
        self.assertIsNotNone(probed)
        self.assertTrue(probed.is_readable)
        self.assertTrue(probed.has_playable_av)
        self.assertEqual(probed.container_name, VideoContainer.MP4)
        self.assertEqual(probed.first_audio_stream.codec_name, "aac")

    def test_stats_health_threshold_and_report_metadata(self):
        # 1 readable file + 1 corrupt unreadable file = 50% readable -> NOT healthy
        self._gen_flac(self.root / "good.flac", genre=None)
        (self.root / "corrupt.flac").write_bytes(b"not a real flac file")

        runner = CliRunner()
        res = runner.invoke(
            cli_runner,
            ["stats", str(self.root), f"--report-path={self.root}"],
        )
        self.assertEqual(res.exit_code, 0, msg=res.output)
        self.assertNotIn("Your media library looks healthy", res.output)

        stats_json_path = self.root / "audiotown_report" / "stats" / "stats.json"
        self.assertTrue(stats_json_path.exists())
        payload = json.loads(stats_json_path.read_text(encoding="utf-8"))
        # Version must not have extra 'f' prefix
        version_lines = [m for m in payload["metadata"] if m.startswith("Version: ")]
        self.assertEqual(len(version_lines), 1)
        self.assertFalse(version_lines[0].startswith("Version: f"))


if __name__ == "__main__":
    unittest.main()
