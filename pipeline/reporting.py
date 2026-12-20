"""Summarize rule outcomes without conflating different failure units."""
from datetime import datetime, timezone


def build_report(results):
    counts = dict.fromkeys(('PASS', 'FAIL', 'ERROR', 'SKIPPED'), 0)
    blocking = False
    for result in results:
        status = result['status']
        counts[status] += 1
        if status == 'FAIL' and result['severity'] == 'error':
            blocking = True
    exit_code = 2 if counts['ERROR'] else int(blocking)
    return {'version': 1, 'generated_at': datetime.now(timezone.utc).isoformat(),
            'summary': counts, 'exit_code': exit_code, 'results': results}
