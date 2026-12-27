"""Terminalde sohbet. Örnek: python main.py --demo --verbose"""
import argparse
import sys
from datetime import date

from dotenv import load_dotenv

from src.agent import Agent
from src.config import ROOT, load_config
from src.db import Database, seed_demo
from src.tools import ExpenseTools


def build_tools(demo=False, today=None, in_memory=False):
    """Terminal, web sayfası ve bildirim aynı kurulumu kullanır."""
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")
    demo = demo or today is not None
    cfg = load_config(demo=demo)
    db_path = ROOT / "data" / ("demo.db" if demo else "expenses.db")
    if demo and not in_memory:
        db_path.unlink(missing_ok=True)  # demo her seferinde temiz başlar
    excel = ROOT / "output" / ("demo_rapor.xlsx" if demo else "sabit_giderler_takip.xlsx")
    tools = ExpenseTools(cfg, Database(":memory:" if in_memory else str(db_path)), excel, today)
    if demo:
        seed_demo(tools.db, cfg, tools.today, ["internet"])
    return tools


def main():
    parser = argparse.ArgumentParser(description="Sabit gider takip agentı")
    parser.add_argument("--demo", action="store_true", help="Sentetik veriyle, ayrı veritabanında çalış")
    parser.add_argument("--simulate-date", type=date.fromisoformat, help="Demo: bugünü bu tarih say")
    parser.add_argument("--verbose", action="store_true", help="Araç çağrılarını göster")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    tools = build_tools(args.demo, args.simulate_date)

    agent = Agent(tools, args.verbose)
    print("Merhaba! Ödemelerini yazabilirsin. Çıkmak için 'q'.")
    while True:
        try:
            text = input("\nSen: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() == "q":
            break
        if text:
            print(f"Agent: {agent.handle(text)}")


if __name__ == "__main__":
    main()
