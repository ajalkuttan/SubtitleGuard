import unittest

from subtitleguard.validator import parse_srt, validate_srt, timestamp_to_seconds


VALID = """1
00:00:01,000 --> 00:00:03,000
Hello world.

2
00:00:04,000 --> 00:00:06,000
നമസ്കാരം
"""


class ValidatorTests(unittest.TestCase):
    def test_timestamp_conversion(self):
        self.assertAlmostEqual(timestamp_to_seconds("00:01:02,500"), 62.5)

    def test_parses_two_cues_and_unicode(self):
        cues, issues = parse_srt(VALID)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[1]["text"], "നമസ്കാരം")
        self.assertEqual(issues, [])

    def test_detects_overlap(self):
        content = """1
00:00:01,000 --> 00:00:04,000
First

2
00:00:03,000 --> 00:00:05,000
Second
"""
        result = validate_srt(content)
        self.assertIn("OVERLAP", [issue["code"] for issue in result["issues"]])

    def test_detects_media_duration_exceeded(self):
        result = validate_srt(VALID, media_duration=5)
        self.assertIn("EXCEEDS_MEDIA_DURATION", [x["code"] for x in result["issues"]])

    def test_empty_file(self):
        result = validate_srt("")
        self.assertIn("EMPTY_FILE", [x["code"] for x in result["issues"]])


if __name__ == "__main__":
    unittest.main()
