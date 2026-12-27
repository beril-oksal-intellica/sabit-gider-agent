"""Formüllü, 3 sekmeli Excel raporu."""
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

MONEY = '#,##0.00 "TL"'
COLORS = {"PAID": "C6EFCE", "OVERDUE": "FFC7CE", "IN_WINDOW": "FFEB9C",
          "SNOOZED": "DDEBF7", "SKIPPED": "D9D9D9"}


def _day(value):
    return date.fromisoformat(value) if value else None


def _sheet(ws, headers, rows):
    ws.append(headers)
    for row in rows:
        ws.append(row)
    for cells in ws.iter_rows():
        for cell in cells:
            header = headers[cell.column - 1]
            cell.font = Font(name="Arial", bold=cell.row == 1, color="FFFFFF" if cell.row == 1 else "000000")
            if cell.row == 1:
                cell.fill = PatternFill("solid", fgColor="1F4E78")
                cell.alignment = Alignment(horizontal="center", wrap_text=True)
                continue
            # Serbest metin "=" ile başlasa da formül sayılmasın
            if header in ("Gider Adı", "Kategori", "Ödeme Kanalı", "Notlar"):
                cell.data_type = "s" if isinstance(cell.value, str) else cell.data_type
            if "Tutar" in header or header in ("Fark", "Toplam Beklenen", "Toplam Ödenen",
                                               "Kalan Ödenecek", "Önceki Aya Göre"):
                cell.number_format = MONEY
            if "Tarihi" in header or header == "Başlangıç":
                cell.number_format = "DD.MM.YYYY"
            if header == "Durum" and cell.value in COLORS:
                cell.fill = PatternFill("solid", fgColor=COLORS[cell.value])
    for cell in ws[1]:
        ws.column_dimensions[cell.column_letter].width = 24
    ws.freeze_panes = "A2"


def export_workbook(states, active_period, path):
    wb = Workbook()
    active = wb.active
    active.title = "Sabit_Giderler"
    shown = [s for s in states
             if s["period"] == active_period
             or (s["period"] < active_period and s["status"] not in ("PAID", "SKIPPED"))]
    _sheet(active, ["Gider Adı", "Kategori", "Tip", "Dönem", "Başlangıç", "Son Ödeme Tarihi", "Durum",
                    "Beklenen Tutar", "Ödenen Tutar", "Fark", "Ödeme Tarihi", "Ödeme Kanalı",
                    "Gecikme Günü", "Anomali", "Notlar"],
           [[s["name"], s["category"], "Sabit" if s["amount_type"] == "fixed" else "Değişken",
             s["period"], _day(s["start_date"]), _day(s["due_date"]), s["status"], s["expected_amount"],
             s["amount"], f'=IF(I{n}="","",I{n}-H{n})', _day(s["paid_date"]), s["payment_channel"],
             s["overdue_days"], "EVET" if s["anomaly_flag"] else "", s["notes"]]
            for n, s in enumerate(shown, 2)])

    summary = wb.create_sheet("Aylik_Ozet")
    history = wb.create_sheet("Gecmis_Hareketler")
    _sheet(history, ["Dönem", "Gider Adı", "Durum", "Beklenen Tutar", "Ödenen Tutar", "Ödeme Tarihi",
                     "Ödeme Kanalı", "Gecikme Günü", "Anomali", "Notlar"],
           [[s["period"], s["name"], s["status"], s["expected_amount"], s["amount"], _day(s["paid_date"]),
             s["payment_channel"], s["overdue_days"], "EVET" if s["anomaly_flag"] else "", s["notes"]]
            for s in sorted(states, key=lambda s: (s["period"], s["name"]))])

    end = max(len(states) + 1, 2)
    period, status, expected, paid = (f"Gecmis_Hareketler!${c}$2:${c}${end}" for c in "ACDE")
    lines = []
    for n, value in enumerate(sorted({s["period"] for s in states}), 2):
        match = f"{period},A{n}"
        lines.append([
            value,
            f'=SUMIFS({expected},{match})-SUMIFS({expected},{match},{status},"SKIPPED")',
            f"=SUMIFS({paid},{match})",
            f'=B{n}-SUMIFS({expected},{match},{status},"PAID")',
            f'=COUNTIFS({match},{status},"OVERDUE")',
            f'=SUMIFS({expected},{match},{status},"OVERDUE")',
            f"=C{n}-C{n - 1}" if n > 2 else None,
        ])
    _sheet(summary, ["Dönem", "Toplam Beklenen", "Toplam Ödenen", "Kalan Ödenecek", "Geciken Adet",
                     "Geciken Tahmini Tutar", "Önceki Aya Göre"], lines)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
