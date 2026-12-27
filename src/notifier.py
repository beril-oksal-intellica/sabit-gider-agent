"""Birleşik hatırlatma metni ve Windows bildirimi."""


def build_message(items):
    """Gecikenler > son günü yaklaşanlar > diğer açıklar. Sorulacak bir şey yoksa None."""
    overdue, closing, opened = [], [], []
    for s in sorted(items, key=lambda s: (-s["overdue_days"], s["due_date"])):
        if s["status"] == "OVERDUE":
            overdue.append(f"- {s['name']} ({s['period']}): {s['overdue_days']} gündür gecikmede")
        elif s["status"] == "DUE" or s["snooze_due"]:
            left = s["days_to_due"]
            if left <= 2:
                closing.append(f"- {s['name']}: " + ("bugün son gün" if left == 0 else f"son ödemeye {left} gün"))
            else:
                due = ".".join(reversed(s["due_date"].split("-")))
                opened.append(f"- {s['name']}: son ödeme {due}")
    groups = (("GECİKEN", overdue), ("SON GÜN YAKLAŞIYOR", closing), ("ÖDENECEK", opened))
    body = "\n\n".join(f"{title}\n" + "\n".join(lines) for title, lines in groups if lines)
    return body + "\n\nBunlardan ödediklerin var mı? Ne kadar ödedin?" if body else None


def summary(items):
    """Bildirim kutusuna sığacak kısa metin."""
    overdue = [s["name"] for s in items if s["status"] == "OVERDUE"]
    open_ = [s["name"] for s in items if s["status"] == "DUE" or s["snooze_due"]]
    parts = []
    if overdue:
        parts.append(f"Geciken: {', '.join(overdue)}")
    if open_:
        parts.append(f"Ödenecek: {', '.join(open_)}")
    return "\n".join(parts)


def send_toast(text, url):
    from winotify import Notification  # yalnızca Windows

    Notification(app_id="Sabit Gider Takip", title="Ödeme hatırlatması", msg=text,
                 duration="long", launch=url).show()
