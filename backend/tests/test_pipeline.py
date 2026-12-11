import unittest

from app.detector import LogAnomalyDetector, summarize_patterns
from app.log_parser import LogParser


class LogParserTests(unittest.TestCase):
    def test_extracts_iso_timestamp_and_normalizes_variable_values(self):
        parser = LogParser()
        first = parser.parse("2026-01-01T12:00:00Z INFO request 123 from 10.1.2.3")
        second = parser.parse("2026-01-01T12:00:01Z INFO request 456 from 10.2.3.4")
        self.assertEqual(first.level, "INFO")
        self.assertEqual(first.timestamp.year, 2026)
        self.assertTrue(first.template == second.template or "<*>" in second.template)

    def test_rejects_empty_lines(self):
        with self.assertRaises(ValueError):
            LogParser().parse("   ")


class DetectorTests(unittest.TestCase):
    def test_fatal_failure_is_flagged_and_grouped(self):
        detector = LogAnomalyDetector()
        normal = detector.parser.parse("2026-01-01T12:00:00Z INFO health check passed for service api")
        event = detector.parser.parse("2026-01-01T12:00:00Z FATAL database unavailable")
        detector.score([normal, event])
        self.assertFalse(normal.is_anomaly)
        self.assertTrue(event.is_anomaly)
        self.assertGreater(event.anomaly_score, normal.anomaly_score)
        self.assertGreaterEqual(event.anomaly_score, 0.85)
        patterns = summarize_patterns([event])
        self.assertEqual(patterns[0]["count"], 1)


if __name__ == "__main__":
    unittest.main()
