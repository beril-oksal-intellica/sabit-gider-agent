"""Agent araçları. Tarih, gecikme ve sapma hesapları burada yapılır; LLM hesap yapmaz."""
import json
import math
from datetime import date

from .db import period_dates, shift_period
from .excel_exporter import export_workbook

DONE = ("PAID", "SKIPPED")


def check_period(period):
    if len(period) != 7:
        raise ValueError("period YYYY-MM biçiminde olmalı")
    date.fromisoformat(period + "-01")
    return period


class ExpenseTools:
    def __init__(self, cfg, db, excel_path, today=None):
        self.cfg, self.db, self.excel_path = cfg, db, excel_path
        self.fixed_today = today
        self.expenses = {e["id"]: e for e in cfg["expenses"]}
        self.turn = 0
        self.pending = {}  # (gider, dönem, tutar) -> uyarının verildiği tur

    @property
    def today(self):
        return self.fixed_today or date.today()

    def new_turn(self):
        """Her kullanıcı mesajında çağrılır; onay ancak sonraki mesajda geçerli olur."""
        self.turn += 1

    def state(self, expense, period, target):
        row = self.db.get(expense["id"], period) or {}
        start, due = period_dates(expense, period)
        status = row.get("status")
        if status not in DONE:
            if target > due:
                status = "OVERDUE"
            elif status != "SNOOZED":
                status = "DUE" if target >= start else "UPCOMING"
        return {
            "expense_id": expense["id"], "name": expense["name"], "category": expense["category"],
            "amount_type": expense["amount_type"], "expected_amount": expense["expected_amount"],
            "period": period, "status": status,
            "start_date": start.isoformat(), "due_date": due.isoformat(),
            "days_to_due": (due - target).days,
            "overdue_days": (target - due).days if status == "OVERDUE" else 0,
            "snooze_due": status == "SNOOZED" and row["remind_on"] <= target.isoformat(),
            "amount": row.get("amount"), "paid_date": row.get("paid_date"),
            "payment_channel": row.get("payment_channel") or expense["payment_channel"],
            "remind_on": row.get("remind_on"), "anomaly_flag": bool(row.get("anomaly_flag")),
            "notes": row.get("notes") or "",
        }

    def states(self, target):
        """Takibin başından hedef aya kadar tüm dönemler."""
        out, last = [], target.strftime("%Y-%m")
        for expense in self.expenses.values():
            period = self.db.history_start(expense["first_period"])
            while period <= last:
                out.append(self.state(expense, period, target))
                period = shift_period(period, 1)
        return out

    # --- araçlar ---
    def list_expenses(self):
        return {"currency": self.cfg["currency"], "expenses": list(self.expenses.values())}

    def get_status_for_date(self, target_date):
        target = date.fromisoformat(target_date)
        current = target.strftime("%Y-%m")
        items = [s for s in self.states(target) if s["period"] == current or s["status"] not in DONE]
        return {"date": target_date, "items": items}

    def get_overdue_summary(self, target_date):
        items = [s for s in self.states(date.fromisoformat(target_date)) if s["status"] == "OVERDUE"]
        items.sort(key=lambda s: -s["overdue_days"])
        return {"date": target_date, "items": items,
                "total_expected": sum(s["expected_amount"] for s in items)}

    def record_payment(self, expense_id, period, amount=None, paid_date=None,
                       payment_channel=None, note="", force=False):
        expense = self._expense(expense_id)
        check_period(period)
        paid_date = paid_date or self.today.isoformat()
        if date.fromisoformat(paid_date) > self.today:
            raise ValueError("Ödeme tarihi gelecekte olamaz")
        expected = expense["expected_amount"]
        fixed = expense["amount_type"] == "fixed"
        if amount is None:
            question = (f"{expense['name']} için {expected:.2f} TL olarak kaydedeyim mi?" if fixed
                        else f"{expense['name']} için ne kadar ödedin?")
            return {"saved": False, "needs": "amount", "question": question}
        amount = float(amount)
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Tutar pozitif bir sayı olmalı")

        warnings, anomaly = [], False
        row = self.db.get(expense_id, period)
        if row and row["status"] == "PAID":
            warnings.append(f"{expense['name']} ({period}) zaten {row['amount']:.2f} TL ödenmiş.")
        if fixed and amount != expected:
            anomaly = True
            warnings.append(f"Sabit tutar {expected:.2f} TL, girilen {amount:.2f} TL.")
        history = self.db.history(expense_id, period)
        if not fixed:
            # Geçmiş yoksa Excel'deki tahmini tutar referans alınır
            average = sum(history) / len(history) if history else expected
            label = "Geçmiş ortalama" if history else "Tahmini tutar"
            deviation = (amount - average) / average * 100
            if abs(deviation) > self.cfg["anomaly_threshold_pct"]:
                anomaly = True
                warnings.append(f"{label} {average:.2f} TL, girilen {amount:.2f} TL ({deviation:+.1f}%).")

        key = (expense_id, period, amount)
        if warnings:
            if not (force and self.pending.get(key, self.turn) < self.turn):
                self.pending.setdefault(key, self.turn)
                return {"saved": False, "needs": "confirmation", "anomaly_flag": anomaly,
                        "question": " ".join(warnings) + " Yine de kaydedeyim mi?"}
        self.pending.pop(key, None)
        channel = payment_channel or expense["payment_channel"]
        self.db.upsert(expense_id, period, status="PAID", amount=amount, paid_date=paid_date,
                       payment_channel=channel, anomaly_flag=anomaly, notes=note)
        return {"saved": True, "expense_id": expense_id, "period": period, "amount": amount,
                "paid_date": paid_date, "payment_channel": channel, **self._refresh()}

    def snooze_expense(self, expense_id, period, remind_on, note=""):
        expense = self._open(expense_id, period)
        due = period_dates(expense, period)[1]
        remind = date.fromisoformat(remind_on)
        if self.today >= due:
            raise ValueError("Son ödeme günü geldi veya geçti; hatırlatma susturulamaz")
        if not self.today < remind <= due:
            raise ValueError(f"Hatırlatma tarihi bugünden sonra ve en geç {due.isoformat()} olmalı")
        self.db.upsert(expense_id, period, status="SNOOZED", remind_on=remind_on, notes=note)
        return {"saved": True, "expense_id": expense_id, "period": period,
                "remind_on": remind_on, **self._refresh()}

    def skip_expense(self, expense_id, period, reason):
        self._open(expense_id, period)
        if not reason.strip():
            raise ValueError("Atlama sebebi gerekli")
        self.db.upsert(expense_id, period, status="SKIPPED", notes=reason)
        return {"saved": True, "expense_id": expense_id, "period": period, **self._refresh()}

    def undo_record(self, expense_id, period):
        self._expense(expense_id)
        if not self.db.delete(expense_id, check_period(period)):
            raise ValueError("Geri alınacak kayıt yok")
        return {"saved": True, "expense_id": expense_id, "period": period, **self._refresh()}

    def export_to_excel(self, period=None):
        period = check_period(period or self.today.strftime("%Y-%m"))
        export_workbook(self.states(self.today), period, self.excel_path)
        return {"path": str(self.excel_path)}

    # --- yardımcılar ---
    def _expense(self, expense_id):
        if expense_id not in self.expenses:
            raise ValueError(f"Bilinmeyen gider: {expense_id}. Geçerli: {', '.join(self.expenses)}")
        return self.expenses[expense_id]

    def _open(self, expense_id, period):
        expense = self._expense(expense_id)
        row = self.db.get(expense_id, check_period(period))
        if row and row["status"] in DONE:
            raise ValueError("Bu dönem kapanmış; önce kaydı geri almak gerekir")
        return expense

    def _refresh(self):
        try:
            self.export_to_excel()
            return {}
        except PermissionError:
            return {"excel_warning": "Kaydedildi ama Excel açık olduğu için rapor güncellenemedi."}

    def call(self, name, args):
        try:
            if name not in {s["name"] for s in SCHEMAS}:
                raise ValueError(f"Bilinmeyen araç: {name}")
            result = getattr(self, name)(**args)
        except (ValueError, TypeError, AttributeError) as exc:
            result = {"error": str(exc)}
        self.db.log(name, args, json.dumps(result, ensure_ascii=False))
        return result


def _schema(name, description, required=(), optional=()):
    kinds = {"amount": "number", "force": "boolean"}
    hints = {"period": "YYYY-MM", "paid_date": "YYYY-MM-DD", "remind_on": "YYYY-MM-DD",
             "target_date": "YYYY-MM-DD"}
    properties = {k: {"type": kinds.get(k, "string"),
                      **({"description": hints[k]} if k in hints else {})}
                  for k in (*required, *optional)}
    return {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": list(required)}}


KEY = ["expense_id", "period"]
SCHEMAS = [
    _schema("list_expenses", "Tanımlı giderleri listeler."),
    _schema("get_status_for_date", "Tarihteki gider durumları; eski açık borçlar dahil.", ["target_date"]),
    _schema("get_overdue_summary", "Yalnızca geciken giderler ve toplamı.", ["target_date"]),
    _schema("record_payment", "Ödeme kaydeder. Kullanıcı tutar söylemediyse amount gönderme. "
            "force yalnızca kullanıcı uyarıyı sonraki mesajında onayladıysa true olur.",
            KEY, ["amount", "paid_date", "payment_channel", "note", "force"]),
    _schema("snooze_expense", "Hatırlatmayı en geç son ödeme gününe erteler.", [*KEY, "remind_on"], ["note"]),
    _schema("skip_expense", "Gideri o dönem için atlar.", [*KEY, "reason"]),
    _schema("undo_record", "Yanlış kaydı (ödeme, erteleme, atlama) geri alır.", KEY),
    _schema("export_to_excel", "Excel raporunu yeniden üretir.", [], ["period"]),
]
