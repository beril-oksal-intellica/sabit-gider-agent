"""Gider tanımlarını Excel'den okur ve doğrular."""
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
REAL_FILE = ROOT / "config" / "ornek_giderler.xlsx"      # kişisel, .gitignore içinde
EXAMPLE_FILE = ROOT / "config" / "giderler.example.xlsx"  # sentetik, repoda

COLUMNS = ["ad", "kategori", "tip", "tutar", "baslangic_gunu", "son_gun", "odeme_kanali"]
TYPES = {"sabit": "fixed", "degisken": "variable"}
TR = str.maketrans("çğıöşüÇĞİIÖŞÜ", "cgiosucgiiosu")


def slug(text):
    """'Doğalgaz Faturası' -> 'dogalgaz_faturasi'"""
    return "_".join(str(text).translate(TR).lower().split())


def to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value).strip(), "%d.%m.%Y").date()


def parse_row(row):
    missing = [c for c in COLUMNS if row[c] is None or str(row[c]).strip() == ""]
    if missing:
        raise ValueError(f"boş alan: {', '.join(missing)}")
    kind = TYPES.get(slug(row["tip"]))
    if kind is None:
        raise ValueError("tip 'Sabit' veya 'Değişken' olmalı")
    amount = float(row["tutar"])
    if amount <= 0:
        raise ValueError("tutar sıfırdan büyük olmalı")
    start, due = to_date(row["baslangic_gunu"]), to_date(row["son_gun"])
    month_gap = (due.year - start.year) * 12 + due.month - start.month
    same_month = month_gap == 0 and due >= start
    next_month = month_gap == 1 and due.day < start.day
    if not (same_month or next_month):
        raise ValueError("son_gun, baslangic_gunu'nden sonra ve bir aydan kısa süre içinde olmalı")
    return {
        "id": slug(row["ad"]),
        "name": str(row["ad"]).strip(),
        "category": str(row["kategori"]).strip(),
        "amount_type": kind,
        "expected_amount": amount,
        "start_day": start.day,
        "due_day": due.day,
        "due_next_month": next_month,
        "first_period": start.strftime("%Y-%m"),
        "payment_channel": str(row["odeme_kanali"]).strip(),
    }


def load_config(path=None, demo=False):
    if path is None:
        path = REAL_FILE if REAL_FILE.exists() and not demo else EXAMPLE_FILE
    path = Path(path)
    workbook = load_workbook(path, read_only=True, data_only=True)
    rows = list(workbook.worksheets[0].iter_rows(values_only=True))
    workbook.close()
    header = [slug(c) for c in rows[0] if c is not None] if rows else []
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        raise ValueError(f"{path.name}: eksik kolon: {', '.join(missing)}")
    names = [slug(c) if c is not None else "" for c in rows[0]]

    expenses, errors, seen = [], [], set()
    for number, values in enumerate(rows[1:], start=2):
        if all(v is None for v in values):
            continue
        row = {c: None for c in COLUMNS} | dict(zip(names, values))
        try:
            expense = parse_row(row)
            if expense["id"] in seen:
                raise ValueError(f"aynı gider iki kez yazılmış: {expense['name']}")
            seen.add(expense["id"])
            expenses.append(expense)
        except ValueError as exc:
            errors.append(f"satır {number}: {exc}")
    if errors:
        raise ValueError(f"{path.name} hatalı:\n" + "\n".join(errors))
    if not expenses:
        raise ValueError(f"{path.name}: hiç gider yok")
    return {"currency": "TRY", "anomaly_threshold_pct": 30, "expenses": expenses}


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    for e in load_config(demo="--demo" in sys.argv)["expenses"]:
        due = f"{e['due_day']}{' (ertesi ay)' if e['due_next_month'] else ''}"
        print(f"{e['name']:<16} {e['amount_type']:<9} {e['expected_amount']:>10.2f} TL  "
              f"{e['start_day']:>2} -> {due:<14} {e['payment_channel']}")
