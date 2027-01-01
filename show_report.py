"""تحويل تقرير Markdown إلى صفحة HTML عربية (من اليمين لليسار) وفتحها."""
import html
import re
import sys
import webbrowser
from pathlib import Path

STYLE = """body{font-family:Tahoma,Arial,sans-serif;max-width:800px;margin:30px auto;padding:0 16px}
table{border-collapse:collapse;margin:12px 0}
td,th{border:1px solid #bbb;padding:6px 16px;text-align:right}
th{background:#eef2f7}"""


def to_html(text: str) -> str:
    """تحويل العناوين والجداول والفقرات المستخدمة في التقرير."""
    body, rows = [], []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            if not line.startswith("|---"):
                cells = re.split(r"(?<!\\)\|", line)[1:-1]
                rows.append([html.escape(c.strip().replace("\\|", "|")) for c in cells])
            continue
        if rows:
            body.append("<table>")
            for i, row in enumerate(rows):
                tag = "th" if i == 0 else "td"
                body.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in row) + "</tr>")
            body.append("</table>")
            rows = []
        heading = re.match(r"(#{1,3}) (.*)", line)
        if heading:
            level = len(heading[1])
            body.append(f"<h{level}>{html.escape(heading[2])}</h{level}>")
        elif line:
            body.append(f"<p>{html.escape(line.lstrip('> ').replace('`', ''))}</p>")
    return ('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f"<title>تقرير البيانات</title><style>{STYLE}</style></head>"
            f"<body>{''.join(body)}</body></html>")


if __name__ == "__main__":
    source = Path(sys.argv[1]).resolve()
    target = source.with_suffix(".html")
    target.write_text(to_html(source.read_text(encoding="utf-8")), encoding="utf-8")
    webbrowser.open(target.as_uri())
