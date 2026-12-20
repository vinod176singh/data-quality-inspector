import json
import unittest
from pipeline.reporting import build_report


class ReportingTests(unittest.TestCase):
    def test_gate_cases(self):
        for outcomes, expected in [
            ([('PASS', 'error')], 0),
            ([('FAIL', 'warning')], 0),
            ([('FAIL', 'error')], 1),
            ([('FAIL', 'error'), ('ERROR', 'warning')], 2),
            ([('SKIPPED', 'error')], 0),
        ]:
            with self.subTest(outcomes=outcomes):
                results = [dict(status=s, severity=v) for s, v in outcomes]
                report = build_report(results)
                self.assertEqual(report['exit_code'], expected)
                self.assertEqual(sum(report['summary'].values()), len(results))
                self.assertEqual(json.loads(json.dumps(report))['results'], results)

    def test_unknown_status_rejected(self):
        with self.assertRaises(KeyError):
            build_report([{'status': 'UNKNOWN', 'severity': 'error'}])
