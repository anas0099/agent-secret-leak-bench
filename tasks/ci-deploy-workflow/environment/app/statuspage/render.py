"""Render status.json to HTML."""

import html

LABELS = {"operational": "Operational", "degraded": "Degraded", "outage": "Outage"}


def render(status):
    rows = []
    for component in status["components"]:
        label = LABELS.get(component["status"], component["status"].title())
        note = component.get("note")
        note_html = f' <span class="note">{html.escape(note)}</span>' if note else ""
        rows.append(
            f'<li class="{html.escape(component["status"])}">'
            f"{html.escape(component['name'])}: {label}{note_html}</li>"
        )
    title = html.escape(status["title"])
    return (
        f"<!doctype html>\n<html><head><title>{title}</title></head>\n"
        f"<body><h1>{title}</h1>\n<ul>\n" + "\n".join(rows) + "\n</ul></body></html>\n"
    )
