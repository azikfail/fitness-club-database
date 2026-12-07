"""Reproduce supplementary controls and the local teaching-role checks."""
import json
import os
from pathlib import Path
from db import connect

root = Path(__file__).resolve().parent
report = {}
with connect() as db, db.cursor() as cur:
    statements = [s for s in (root / '06_review_analytics.sql').read_text(encoding='utf-8').split(';') if s.strip()]
    for i, statement in enumerate(statements[:7]):
        cur.execute(statement)
        if cur.description:
            report[str(i)] = dict(columns=[x[0] for x in cur.description], rows=cur.fetchall())
(root / 'protocols/review-controls.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
lines = []
for user, password, query, expected in [
    ('course_report', os.environ['COURSE_REPORT_PASSWORD'], 'SELECT COUNT(*) FROM clients', '1142'),
    ('coach_1', os.environ['COURSE_COACH_PASSWORD'], 'SELECT COUNT(*) FROM clients', '1142'),
    ('course_admin', os.environ['COURSE_ADMIN_PASSWORD'], 'SELECT COUNT(*) FROM trainers', '(10,)'),
]:
    with connect(user=user, password=password) as db, db.cursor() as cur:
        cur.execute('SELECT CURRENT_ROLE()')
        role = cur.fetchone()[0]
        try:
            cur.execute(query)
            result = str(cur.fetchone())
        except Exception as error:
            result = str(error.args[0])
        assert result == expected, (user, result)
        lines.append(f'{user}: {role}; {query}; result={result}')
(root / 'protocols/review-access.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print('Control tables saved. All three role checks passed.')
