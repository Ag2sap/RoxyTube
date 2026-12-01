import sys
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from youtube_policy import (  # noqa: E402
    is_youtube_rate_limited,
    mpv_ytdl_raw_options,
    ytdlp_network_arguments,
    youtube_playback_error_hint,
)


class YouTubePolicyTests(unittest.TestCase):
    def test_network_retries_are_bounded_and_backed_off(self):
        args = ytdlp_network_arguments()
        self.assertEqual(args.count("--retries"), 1)
        self.assertEqual(args[args.index("--retries") + 1], "3")
        self.assertIn("http:exp=1:8", args)
        self.assertIn("extractor:exp=1:4", args)

    def test_mpv_options_keep_default_clients_and_android_fallback(self):
        options = mpv_ytdl_raw_options("720p")
        self.assertIn("format-sort=res:720", options)
        self.assertIn("extractor-args=[youtube:player_client=default,android]", options)
        self.assertIn("sleep-requests=1", options)
        self.assertIn("retry-sleep=[http:exp=1:8]", options)

    def test_auto_quality_keeps_existing_resolution_policy(self):
        options = mpv_ytdl_raw_options("Auto")
        self.assertIn("format-sort=res:1080", options)

    def test_recoverable_webpage_429_warning_does_not_block_fallbacks(self):
        log = "WARNING: Unable to download webpage: HTTP Error 429: Too Many Requests"
        self.assertFalse(is_youtube_rate_limited(log))
        self.assertEqual(youtube_playback_error_hint(log), "")

    def test_terminal_http_429_is_not_misclassified_as_quality_failure(self):
        log = "ERROR: [youtube] HTTP Error 429: Too Many Requests"
        self.assertTrue(is_youtube_rate_limited(log))
        self.assertIn("HTTP 429", youtube_playback_error_hint(log))
        self.assertIn("tidak menurunkan resolusi", youtube_playback_error_hint(log))

    def test_sabr_failure_has_specific_hint(self):
        log = "Some formats are missing a URL; SABR-only streaming experiment"
        self.assertIn("SABR", youtube_playback_error_hint(log))

    def test_unknown_errors_keep_generic_ui_fallback(self):
        self.assertEqual(youtube_playback_error_hint("decoder init failed"), "")


if __name__ == "__main__":
    unittest.main()
