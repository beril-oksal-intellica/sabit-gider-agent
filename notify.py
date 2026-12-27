"""Günlük kontrol: sorulacak gider varsa Windows bildirimi gönderir."""
import argparse
import socket
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from main import build_tools
from src.notifier import send_toast, summary


def is_running(port):
    with socket.socket() as sock:
        return sock.connect_ex(("127.0.0.1", port)) == 0


def start_server(extra):
    """Sohbet sayfasını penceresiz olarak arka planda başlatır."""
    python = Path(sys.executable).with_name("pythonw.exe")
    command = [str(python if python.exists() else sys.executable),
               str(Path(__file__).with_name("web.py")), "--no-open", *extra]
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(command, creationflags=flags)


def main():
    parser = argparse.ArgumentParser(description="Ödeme hatırlatma bildirimi")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--simulate-date", type=date.fromisoformat)
    args = parser.parse_args()
    demo = args.demo or args.simulate_date is not None
    # Demoda veri sentetik olduğu için bellekte hesaplanır, çalışan sunucuya dokunulmaz
    tools = build_tools(args.demo, args.simulate_date, in_memory=demo)
    text = summary(tools.get_status_for_date(tools.today.isoformat())["items"])
    if not text:
        return  # sessiz gün

    port = 8766 if demo else 8765
    if not is_running(port):
        extra = ["--demo"] if args.demo else []
        if args.simulate_date:
            extra += ["--simulate-date", args.simulate_date.isoformat()]
        start_server(extra)
        for _ in range(40):
            if is_running(port):
                break
            time.sleep(0.25)
    send_toast(text, f"http://127.0.0.1:{port}/")
    time.sleep(10)


if __name__ == "__main__":
    main()
