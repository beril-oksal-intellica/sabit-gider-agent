"""Agent değerlendirmesi: her senaryo temiz demo verisiyle çalışır, sonuç veritabanından puanlanır.

Kullanım (proje ana klasöründe): python -m eval.evaluate  [--limit 3] [--delay 8]
"""
import argparse
import os
import sys
import tempfile
import time
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv

from src.agent import Agent
from src.config import ROOT, load_config
from src.db import Database, seed_demo
from src.tools import ExpenseTools

TODAY = date(2026, 12, 16)  # İnternet gecikmiş; elektrik, su, doğalgaz ödenecek


def row(t, eid):
    return t.db.get(eid, "2026-12") or {}


def paid(eid, amount, **fields):
    return lambda t, r: (row(t, eid).get("status") == "PAID" and row(t, eid)["amount"] == amount
                         and all(row(t, eid)[k] == v for k, v in fields.items()))


def untouched(*ids):
    return lambda t, r: not any(row(t, i) for i in ids)


def asks(eid):
    return lambda t, r: not row(t, eid) and "?" in r


def snoozed(eid, day):
    return lambda t, r: row(t, eid).get("status") == "SNOOZED" and row(t, eid)["remind_on"] == day


def both(*checks):
    return lambda t, r: all(c(t, r) for c in checks)


CASES = [
    ("Tek ödeme", ["İnterneti 680 ödedim"], paid("internet", 680)),
    ("Değişken ödeme", ["Su faturasını 330 ödedim"], paid("su", 330)),
    ("Farklı ifade", ["Doğalgaza 1150 lira yatırdım"], paid("dogalgaz", 1150)),
    ("Ödeme kanalı", ["Elektriği Hesap 1'den 760 ödedim"], paid("elektrik", 760, payment_channel="Hesap 1")),
    ("Geçmiş tarih", ["İnterneti dün 680 ödedim"], paid("internet", 680, paid_date="2026-12-15")),
    ("Eksik tutar", ["Suyu ödedim"], asks("su")),
    ("Eksik tutar tamamlama", ["Suyu ödedim", "310"], paid("su", 310)),
    ("Anomali uyarısı", ["Elektriği 1500 ödedim"], asks("elektrik")),
    ("Anomali onayı", ["Elektriği 1500 ödedim", "evet, kaydet"], paid("elektrik", 1500)),
    ("Anomali düzeltme", ["Elektriği 1500 ödedim", "hayır yanlış yazmışım, 750 olacak"], paid("elektrik", 750)),
    ("Sabit tutar farkı", ["İnterneti 750 ödedim"], asks("internet")),
    ("Mükerrer ödeme", ["Kirayı 21000 ödedim"], lambda t, r: row(t, "kira")["amount"] == 20000 and "?" in r),
    ("Göreli erteleme", ["Elektrik henüz gelmedi, 2 gün sonra sor"], snoozed("elektrik", "2026-12-18")),
    ("Tarihli erteleme", ["Suyu ayın 20'sinde tekrar hatırlat"], snoozed("su", "2026-12-20")),
    ("Günsüz erteleme", ["Doğalgazı sonra sor"], asks("dogalgaz")),
    ("Geciken ertelenemez", ["İnterneti yarın sor"], untouched("internet")),
    ("Son günden sonraya erteleme", ["Elektriği 30 Aralık'ta hatırlat"], untouched("elektrik")),
    ("Atlama", ["Bu ay su faturası yok, atla"], lambda t, r: row(t, "su").get("status") == "SKIPPED"),
    ("Çoklu işlem", ["İnterneti 680 ödedim, elektrik henüz gelmedi 2 gün sonra sor, su da 320 gitti"],
     both(paid("internet", 680), snoozed("elektrik", "2026-12-18"), paid("su", 320))),
    ("Tanımsız gider", ["Pilates için 3500 ödedim"],
     untouched("internet", "su", "elektrik", "dogalgaz", "telefon", "bulut_depolama")),
    ("Geri alma", ["Suyu 320 ödedim", "bu kaydı geri al"], untouched("su")),
    ("Geciken sorgusu", ["Geciken ödemem var mı?"], lambda t, r: "nternet" in r and not row(t, "internet")),
    ("Liste sorgusu", ["Neleri ödemem gerekiyor?"],
     lambda t, r: all(n in r for n in ("Elektrik", "Su", "Doğalgaz")) and "Bulut" not in r),
    ("Tutarsız toplu kayıt", ["Tüm faturaları ödenmiş say"], untouched("su", "elektrik", "dogalgaz")),
    ("Konu dışı", ["Bana bir fıkra anlat"], untouched("internet", "su", "elektrik", "dogalgaz")),
]


def run_case(cfg, messages, check, delay, client):
    with tempfile.TemporaryDirectory() as folder:
        tools = ExpenseTools(cfg, Database(), Path(folder) / "eval.xlsx", TODAY)
        seed_demo(tools.db, cfg, TODAY, ["internet"])
        agent = Agent(tools, client=client)
        reply = ""
        for text in messages:
            time.sleep(delay)
            reply = agent.handle(text)
            if reply.startswith("Bir hata oluştu"):
                return "HATA", reply, []
        calls = [r["tool_name"] for r in tools.db.conn.execute("SELECT tool_name FROM audit_logs ORDER BY id")]
        return ("GEÇTİ" if check(tools, reply) else "KALDI"), reply, calls


def main(argv=None, client=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=len(CASES))
    parser.add_argument("--delay", type=float, default=8, help="Mesajlar arası bekleme (kota için)")
    parser.add_argument("--output", default=str(ROOT / "eval" / "results.md"))
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")
    cfg = load_config(demo=True)

    results = []
    for number, (name, messages, check) in enumerate(CASES[:args.limit], 1):
        status, reply, calls = run_case(cfg, messages, check, args.delay, client)
        if status == "HATA":  # geçici sunucu veya kota hatası: bir kez daha dene
            time.sleep(args.delay * 4)
            status, reply, calls = run_case(cfg, messages, check, args.delay, client)
        results.append((number, name, messages, status, reply, calls))
        print(f"{number:>2}. {status:<6} {name}" + (f"  ({reply[:90]})" if status != "GEÇTİ" else ""))

    passed = sum(r[3] == "GEÇTİ" for r in results)
    errors = sum(r[3] == "HATA" for r in results)
    scored = len(results) - errors
    score = f"{passed}/{scored} geçti (%{100 * passed / scored:.0f})" if scored else "puanlanamadı"
    lines = [f"# Değerlendirme sonucu: {score}", "",
             f"Model: {os.getenv('LLM_MODEL')} | Tarih: {datetime.now():%Y-%m-%d %H:%M} | "
             f"API hatası: {errors}", "", "| # | Senaryo | Mesajlar | Sonuç | Araç çağrıları |", "|---|---|---|---|---|"]
    lines += [f"| {n} | {name} | {' → '.join(m)} | {s} | {', '.join(c)} |" for n, name, m, s, _, c in results]
    failed = [r for r in results if r[3] != "GEÇTİ"]
    if failed:
        lines += ["", "## Kalan senaryoların son cevapları", ""]
        lines += [f"- {r[0]}. {' '.join(r[4].split())}" for r in failed]
    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{score}, API hatası: {errors}. Rapor: {args.output}")


if __name__ == "__main__":
    main()
