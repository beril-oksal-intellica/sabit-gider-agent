"""Yerel sohbet sayfası. Örnek: python web.py --demo"""
import argparse
import json
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

from main import build_tools
from src.agent import Agent
from src.notifier import build_message

PAGE = """<!doctype html>
<html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sabit Gider Takip</title>
<style>
body{font-family:Segoe UI,Arial,sans-serif;background:#f3f5f8;margin:0;color:#1b2430}
main{max-width:640px;margin:0 auto;padding:16px}
h1{font-size:20px;color:#1f4e78}
.msg{white-space:pre-wrap;padding:10px 14px;border-radius:12px;margin:8px 0;background:#fff}
.me{background:#1f4e78;color:#fff;margin-left:20%}
form{display:flex;gap:8px;position:sticky;bottom:0;background:#f3f5f8;padding:12px 0}
input{flex:1;padding:12px;border:1px solid #bbc;border-radius:8px;font-size:15px}
button{padding:12px 18px;border:0;border-radius:8px;background:#1f4e78;color:#fff}
</style>
<main><h1>Sabit Gider Takip</h1><div id="log"></div>
<form id="f"><input id="t" autocomplete="off" placeholder="Örn. İnterneti 680 ödedim" autofocus>
<button id="b">Gönder</button></form></main>
<script>
const log=document.getElementById('log'),t=document.getElementById('t'),b=document.getElementById('b');
function add(text,me){const d=document.createElement('div');d.className='msg'+(me?' me':'');
d.textContent=text;log.appendChild(d);d.scrollIntoView();return d}
fetch('/api/start').then(r=>r.json()).then(d=>add(d.reply));
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const text=t.value.trim();
if(!text||b.disabled)return;add(text,true);t.value='';b.disabled=true;const w=add('…');
try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({text})});w.textContent=(await r.json()).reply}
catch(x){w.textContent='Sunucuya ulaşılamadı.'}b.disabled=false;t.focus()};
</script></html>"""


def make_handler(agent, port):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body, kind="application/json"):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def answer(self, text):
            self.reply(200, json.dumps({"reply": text}, ensure_ascii=False))

        def do_GET(self):
            if self.headers.get("Host") not in hosts:
                return self.reply(403, "{}")
            if self.path == "/":
                return self.reply(200, PAGE, "text/html")
            if self.path == "/api/start":
                tools = agent.tools
                message = build_message(tools.get_status_for_date(tools.today.isoformat())["items"])
                if message:
                    agent.note(message)
                return self.answer(message or "Şu an bekleyen bir ödemen yok.")
            self.reply(404, "{}")

        def do_POST(self):
            # Başka web sitelerinin bu yerel sunucuya istek atmasını engelle
            if (self.headers.get("Host") not in hosts or self.path != "/api/chat"
                    or self.headers.get("Content-Type") != "application/json"):
                return self.reply(403, "{}")
            try:
                length = min(int(self.headers.get("Content-Length", 0)), 10000)
                text = str(json.loads(self.rfile.read(length))["text"]).strip()
            except (ValueError, KeyError, TypeError):
                return self.reply(400, "{}")
            self.answer(agent.handle(text))

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Yerel sohbet sayfası")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--simulate-date", type=date.fromisoformat)
    parser.add_argument("--no-open", action="store_true", help="Tarayıcıyı açma")
    args = parser.parse_args()
    port = 8766 if args.demo or args.simulate_date else 8765
    agent = Agent(build_tools(args.demo, args.simulate_date))
    server = HTTPServer(("127.0.0.1", port), make_handler(agent, port))
    url = f"http://127.0.0.1:{port}/"
    if not args.no_open:
        webbrowser.open(url)
    print(f"Sohbet sayfası: {url} (kapatmak için Ctrl+C)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
