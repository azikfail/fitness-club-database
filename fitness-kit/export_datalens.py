import csv
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from db import connect

output = Path(__file__).resolve().parent.parent / "datalens"
start = date(2025, 1, 1)
end = date(2025, 12, 31)

queries = {
    "attendance.csv": """
        WITH RECURSIVE calendar(day) AS (
          SELECT CAST(%s AS DATE)
          UNION ALL SELECT day + INTERVAL 1 DAY FROM calendar WHERE day < %s
        ), hours(hour_id) AS (
          SELECT 0 UNION ALL SELECT hour_id + 1 FROM hours WHERE hour_id < 23
        )
        SELECT calendar.day AS report_date, h.hour_id,
               LPAD(h.hour_id, 2, '0') AS hour_label,
               COALESCE(e.entries, 0) AS visits,
               IF(WEEKDAY(calendar.day) < 5 AND h.hour_id BETWEEN 7 AND 21,
                  COALESCE(e.entries, 0), NULL) AS weekday_visits
        FROM calendar CROSS JOIN hours h
        LEFT JOIN hourly_entries e ON e.d = calendar.day AND e.h = h.hour_id
        WHERE h.hour_id BETWEEN 7 AND 21 OR e.entries IS NOT NULL
        ORDER BY calendar.day, h.hour_id
    """,
    "sales.csv": """
        SELECT s.d AS report_date, t.tariff_name AS tariff, s.sales, s.revenue
        FROM daily_sales s JOIN tariffs t USING(tariff_id)
        WHERE s.d BETWEEN %s AND %s
        ORDER BY s.d, t.tariff_id
    """,
    "retention.csv": """
        SELECT cohort AS report_date, renewed, eligible
        FROM cohort_retention WHERE cohort BETWEEN %s AND %s AND closed_on <= %s
        ORDER BY cohort
    """,
    "occupancy.csv": """
        SELECT d AS report_date, CONCAT('Тренер ', trainer_id) AS trainer,
               SUM(attended) AS attended, SUM(capacity) AS capacity
        FROM daily_sessions WHERE d BETWEEN %s AND %s
        GROUP BY d, trainer_id ORDER BY d, trainer_id
    """,
}

def main():
    data = {}
    with connect() as db, db.cursor() as cur:
        for name, query in queries.items():
            params = (start, end, end) if name == "retention.csv" else (start, end)
            cur.execute(query, params)
            columns = tuple(x[0] for x in cur.description)
            data[name] = (columns, cur.fetchall())

    attendance = data["attendance.csv"][1]
    sales = data["sales.csv"][1]
    retention = data["retention.csv"][1]
    occupancy = data["occupancy.csv"][1]
    visits_by_month = Counter()
    for day, _, _, visits, _ in attendance:
        visits_by_month[day.month] += visits
    assert sum(visits_by_month.values()) == 20_000 and visits_by_month[9] == 3291
    assert sum(row[3] for row in sales) == Decimal("3576840.00")
    assert sum(row[2] for row in sales) == 800
    assert sum(row[1] for row in retention) == 201
    assert sum(row[2] for row in retention) == 527
    assert [round(Decimal(100) * n / d, 1) for day, n, d in retention if day.month == 9] == [Decimal("26.2")]
    assert sum(row[2] for row in occupancy) == 2945 and sum(row[3] for row in occupancy) == 6725
    weekdays_19 = [r[4] for r in attendance if r[1] == 19 and r[4] is not None]
    assert len(weekdays_19) == 261 and round(sum(weekdays_19) / len(weekdays_19), 2) == 13.10

    output.mkdir(exist_ok=True)
    for name, (columns, rows) in data.items():
        with (output / name).open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            writer.writerows(rows)
        print(f"{name}: {len(rows)} rows")

    # A single dataset lets all five charts use the same date selector.
    with (output / "fitness_dashboard.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("report_date", "metric", "category", "value", "base"))
        writer.writerows((day, "visits", "Входы", n, None) for day, _, _, n, _ in attendance)
        writer.writerows((day, "weekday_hours", f"{hour}:00", n, None)
                         for day, _, hour, _, n in attendance if n is not None)
        writer.writerows((day, "revenue", tariff, amount, None) for day, tariff, _, amount in sales)
        writer.writerows((day, "retention", "Продления", n, base) for day, n, base in retention)
        writer.writerows((day, "occupancy", trainer, n, base) for day, trainer, n, base in occupancy)
    print("Year: 20,000 visits; September: 3,291 visits; September retention: 26.2%")

if __name__ == "__main__":
    main()
