import csv
from datetime import date
from pathlib import Path


source = Path(__file__).resolve().parent / "datalens" / "attendance.csv"
entries = {14: 0, 19: 0}
days = set()
with source.open(encoding="utf-8-sig", newline="") as file:
    for row in csv.DictReader(file):
        day = date.fromisoformat(row["report_date"])
        hour = int(row["hour_id"])
        if day.year == 2025 and day.weekday() < 5 and hour in entries:
            entries[hour] += int(row["weekday_visits"])
            days.add(day)

assert (len(days), entries[19], entries[14]) == (261, 3419, 311), entries
with (Path(__file__).resolve().parent / "Расчёт сценария.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as file:
    out = csv.writer(file, delimiter=";")
    out.writerow([
        "Доля переноса, %", "Будних дней", "Перенесено входов",
        "Входов в 19:00", "Входов в 14:00",
        "В среднем в 19:00", "В среднем в 14:00", "Сумма за два часа",
    ])
    for share in (0, 5, 10, 15):
        moved = (entries[19] * share + 50) // 100
        evening, midday = entries[19] - moved, entries[14] + moved
        assert evening + midday == entries[19] + entries[14]
        out.writerow([
            share, len(days), moved, evening, midday,
            f"{evening / len(days):.2f}".replace(".", ","),
            f"{midday / len(days):.2f}".replace(".", ","), evening + midday,
        ])
