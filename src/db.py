"""SQLite şeması, okuma/yazma yardımcıları, dönem hesapları ve demo verisi."""
import calendar
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

from .config import ROOT, load_config, slug

SCHEMA = """
CREATE TABLE IF NOT EXISTS payments(
  expense_id      TEXT NOT NULL,
  period          TEXT NOT NULL,              -- YYYY-MM (başlangıç gününün ayı)
  status          TEXT NOT NULL CHECK(status IN ('PAID','SNOOZED','SKIPPED')),
  amount          REAL,
  paid_date       TEXT,
  payment_channel TEXT,
  remind_on       TEXT,
  anomaly_flag    INTEGER NOT NULL DEFAULT 0,
  notes           TEXT,
  updated_at      TEXT NOT NULL,
  PRIMARY KEY(expense_id, period));
CREATE TABLE IF NOT EXISTS audit_logs(
  id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, tool_name TEXT NOT NULL,
  arguments_json TEXT, result_summary TEXT);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""
FIELDS = ("status", "amount", "paid_date", "payment_channel", "remind_on", "anomaly_flag", "notes")


def shift_period(period, months):
    year, month = map(int, period.split("-"))
    year, month = divmod(year * 12 + month - 1 + months, 12)
    return f"{year:04d}-{month + 1:02d}"


def clamp_date(period, day):
    """Ayda o gün yoksa ayın son gününe sabitler (31 Şubat -> 28/29 Şubat)."""
    year, month = map(int, period.split("-"))
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def period_dates(expense, period):
    """Bir giderin o dönemdeki (başlangıç, son gün) tarihleri."""
    due_period = shift_period(period, 1) if expense["due_next_month"] else period
    return clamp_date(period, expense["start_day"]), clamp_date(due_period, expense["due_day"])


class Database:
    def __init__(self, path=":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def get(self, expense_id, period):
        row = self.conn.execute("SELECT * FROM payments WHERE expense_id=? AND period=?",
                                (expense_id, period)).fetchone()
        return dict(row) if row else None

    def upsert(self, expense_id, period, **values):
        row = {field: values.get(field) for field in FIELDS}
        row["anomaly_flag"] = int(bool(row["anomaly_flag"]))
        columns = ["expense_id", "period", *FIELDS, "updated_at"]
        data = [expense_id, period, *row.values(), datetime.now().isoformat(timespec="seconds")]
        with self.conn:
            self.conn.execute(f"INSERT OR REPLACE INTO payments({','.join(columns)}) "
                              f"VALUES({','.join('?' * len(columns))})", data)

    def delete(self, expense_id, period):
        """Yanlış girilen kaydı geri alır."""
        with self.conn:
            cursor = self.conn.execute("DELETE FROM payments WHERE expense_id=? AND period=?",
                                       (expense_id, period))
        return cursor.rowcount > 0

    def history(self, expense_id, before_period, limit=3):
        """Anomali kontrolü için son ödenen tutarlar."""
        rows = self.conn.execute(
            "SELECT amount FROM payments WHERE expense_id=? AND period<? AND status='PAID' "
            "ORDER BY period DESC LIMIT ?", (expense_id, before_period, limit))
        return [r["amount"] for r in rows]

    def log(self, tool, args, summary):
        with self.conn:
            self.conn.execute(
                "INSERT INTO audit_logs(timestamp,tool_name,arguments_json,result_summary) VALUES(?,?,?,?)",
                (datetime.now().isoformat(timespec="seconds"), tool,
                 json.dumps(args, ensure_ascii=False, default=str), summary[:500]))

    def history_start(self, default):
        """Demo verisi takibi daha eskiden başlatır; normalde giderin ilk dönemi geçerlidir."""
        row = self.conn.execute("SELECT value FROM meta WHERE key='history_start'").fetchone()
        return row["value"] if row else default

    def set_history_start(self, period):
        with self.conn:
            self.conn.execute("INSERT OR REPLACE INTO meta VALUES('history_start', ?)", (period,))


def seed_demo(db, cfg, ref, leave_unpaid=()):
    """Son 3 ay ve bu ay içinde son günü geçmiş giderleri ödenmiş işaretler (sentetik)."""
    current = ref.strftime("%Y-%m")
    db.set_history_start(shift_period(current, -3))
    for expense in cfg["expenses"]:
        due_periods = [p for p in (shift_period(current, n) for n in range(-3, 1))
                       if period_dates(expense, p)[1] < ref]
        if expense["id"] in leave_unpaid and due_periods:
            due_periods.pop()  # en son dönem gecikmiş kalsın
        for index, period in enumerate(due_periods):
            factor = (0.95, 1.0, 1.05)[index % 3] if expense["amount_type"] == "variable" else 1
            db.upsert(expense["id"], period, status="PAID",
                      amount=round(expense["expected_amount"] * factor, 2),
                      paid_date=period_dates(expense, period)[0].isoformat(),
                      payment_channel=expense["payment_channel"], notes="Sentetik demo verisi")


def import_history(db, cfg, path):
    """Geçmiş tutarları (ad, tutar, donem) ortalama hesabı için yükler; mevcut kaydı ezmez."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    rows = list(workbook.worksheets[0].iter_rows(values_only=True))
    workbook.close()
    header = [slug(c) for c in rows[0]]
    expenses = {e["id"]: e for e in cfg["expenses"]}
    added, unknown = 0, []
    for values in rows[1:]:
        if all(v is None for v in values):
            continue
        row = dict(zip(header, values))
        expense = expenses.get(slug(row["ad"]))
        if expense is None:
            unknown.append(row["ad"])
            continue
        period = str(row["donem"]).strip()[:7]
        if db.get(expense["id"], period) is None:
            db.upsert(expense["id"], period, status="PAID", amount=float(row["tutar"]),
                      notes="Geçmiş veri (tarih bilinmiyor)")
            added += 1
    return added, unknown


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    if "--gecmis" in sys.argv:
        added, unknown = import_history(Database(str(ROOT / "data" / "expenses.db")), load_config(),
                                        ROOT / "config" / "gecmis_tutarlar.xlsx")
        print(f"{added} geçmiş kayıt eklendi. Eşleşmeyen: {unknown or 'yok'}")
        sys.exit()

    sys.stdout.reconfigure(encoding="utf-8")
    path = ROOT / "data" / "demo.db"
    path.unlink(missing_ok=True)
    database = Database(str(path))
    seed_demo(database, load_config(demo=True), date.today(), leave_unpaid=["internet"])
    for row in database.conn.execute(
            "SELECT period, COUNT(*) AS n, SUM(amount) AS total FROM payments GROUP BY period"):
        print(f"{row['period']}: {row['n']} ödeme, {row['total']:.2f} TL")
