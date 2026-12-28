import unittest

from subtitleguard.validator import parse_srt, validate_srt, timestamp_to_seconds


class ValidatorV2Tests(unittest.TestCase):
    def test_timestamp_conversion(self):
        self.assertAlmostEqual(timestamp_to_seconds("00:01:02,500"), 62.5)

    def test_rejects_invalid_minute_and_second(self):
        for value in ("00:60:00,000", "00:00:60,000", "bad"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                timestamp_to_seconds(value)

    def test_parses_bom_crlf_and_malayalam(self):
        source = "\ufeff1\r\n00:00:01,000 --> 00:00:03,000\r\nനമസ്കാരം\r\n"
        cues, issues = parse_srt(source)
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["text"], "നമസ്കാരം")
        self.assertEqual(issues, [])

    def test_empty_file(self):
        result = validate_srt("")
        self.assertIn("EMPTY_FILE", [x["code"] for x in result["issues"]])

    def test_detects_overlap(self):
        source = "1\n00:00:01,000 --> 00:00:04,000\nA\n\n2\n00:00:03,000 --> 00:00:05,000\nB"
        result = validate_srt(source)
        self.assertIn("OVERLAP", [x["code"] for x in result["issues"]])

    def test_detects_out_of_order(self):
        source = "1\n00:00:05,000 --> 00:00:06,000\nA\n\n2\n00:00:01,000 --> 00:00:02,000\nB"
        result = validate_srt(source)
        codes = [x["code"] for x in result["issues"]]
        self.assertIn("OUT_OF_ORDER", codes)

    def test_detects_duplicate_numbers(self):
        source = "1\n00:00:01,000 --> 00:00:02,000\nA\n\n1\n00:00:03,000 --> 00:00:04,000\nB"
        result = validate_srt(source)
        self.assertIn("DUPLICATE_CUE_NUMBER", [x["code"] for x in result["issues"]])

    def test_detects_missing_timestamp(self):
        cues, issues = parse_srt("1\nThis is not a timestamp\nSubtitle text")
        self.assertEqual(cues, [])
        self.assertIn("INVALID_TIMESTAMP", [x["code"] for x in issues])

    def test_detects_empty_cue_text(self):
        result = validate_srt("1\n00:00:01,000 --> 00:00:02,000\n")
        self.assertIn("EMPTY_TEXT", [x["code"] for x in result["issues"]])

    def test_detects_media_duration_exceeded(self):
        source = "1\n00:00:01,000 --> 00:00:06,000\nHello"
        result = validate_srt(source, media_duration=5)
        self.assertIn("EXCEEDS_MEDIA_DURATION", [x["code"] for x in result["issues"]])

    def test_detects_line_layout(self):
        source = "1\n00:00:01,000 --> 00:00:04,000\nabcdefghij\nklmnopqrst\nuvwxyz"
        result = validate_srt(source, max_line_chars=8, max_lines=2)
        codes = [x["code"] for x in result["issues"]]
        self.assertIn("TOO_MANY_LINES", codes)
        self.assertIn("LINE_TOO_LONG", codes)

    def test_duration_weighted_average_cps(self):
        source = "1\n00:00:00,000 --> 00:00:01,000\n1234567890\n\n2\n00:00:02,000 --> 00:00:12,000\n1234567890"
        result = validate_srt(source, cps_limit=100)
        self.assertAlmostEqual(result["stats"]["average_cps"], 20 / 11)

    def test_rejects_invalid_thresholds(self):
        with self.assertRaises(ValueError):
            validate_srt("", cps_limit=0)


if __name__ == "__main__":
    unittest.main()
