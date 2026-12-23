"""Client-facing statement of hours: HTML and PDF. Pure functions; the `hours` script supplies the data."""
import html
import shutil
import subprocess
from datetime import datetime

ESTIMATE_NOTE = ("Hours marked with a dagger were reconstructed from project records (commit history and "
                 "work-session logs) rather than timed as the work happened.")
FALLBACK_DESC = "Project work"

CSS = """
@page { size: Letter; margin: 0.9in 0.85in 1in; @bottom-center { content: counter(page) " / " counter(pages);
  font: 8pt 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #8a8f98; } }
* { box-sizing: border-box; }
body { font: 10pt/1.5 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #1c1f24; margin: 0; }
.head { display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 14pt;
  border-bottom: 2pt solid #1f3a5f; }
h1 { white-space: nowrap; font-size: 20pt; font-weight: 600; letter-spacing: -0.01em; margin: 0; color: #1f3a5f; }
.meta { text-align: right; font-size: 9pt; color: #5b616b; line-height: 1.6; }
.meta b { color: #1c1f24; font-weight: 600; }
.parties { display: flex; gap: 40pt; margin: 22pt 0 6pt; }
.parties > div { flex: 1; }
.label { font-size: 7.5pt; text-transform: uppercase; letter-spacing: 0.09em; color: #8a8f98; margin-bottom: 3pt; }
.name { font-weight: 600; }
.sub { color: #5b616b; }
.project { margin: 16pt 0 18pt; padding: 10pt 12pt; background: #f4f6f9; border-radius: 3pt; display: flex;
  justify-content: space-between; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 7.5pt; text-transform: uppercase; letter-spacing: 0.09em; color: #8a8f98;
  font-weight: 600; padding: 0 0 6pt; border-bottom: 1pt solid #cfd4db; }
td { padding: 8pt 0; border-bottom: 0.5pt solid #e5e8ec; vertical-align: top; }
.num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
th.num { text-align: right; }
td.date { white-space: nowrap; width: 82pt; color: #5b616b; }
td.desc div + div { margin-top: 2pt; }
.dag { color: #8a8f98; }
.totals { margin: 14pt 0 0 auto; width: 52%; }
.totals td { border: none; padding: 3pt 0; }
.totals tr.due td { border-top: 1.5pt solid #1f3a5f; padding-top: 8pt; font-size: 12pt; font-weight: 600;
  color: #1f3a5f; }
.notes { margin-top: 28pt; font-size: 8.5pt; color: #5b616b; line-height: 1.55; }
.notes p { margin: 0 0 5pt; }
tr { page-break-inside: avoid; }
"""


def e(s):
    return html.escape(s or "")


def day(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%b %-d, %Y")


def group(rows):
    """One line per date: rounded hours, the distinct descriptions in order, and whether any hours are estimates."""
    by_date = {}
    for row in rows:
        line = by_date.setdefault(row["date"], {"minutes": 0, "descs": [], "est": False})
        line["minutes"] += int(row["minutes"])
        desc = (row.get("desc") or "").strip() or FALLBACK_DESC
        if desc not in line["descs"]:
            line["descs"].append(desc)
        line["est"] = line["est"] or row["source"] == "estimate"
    return [
        {**line, "date": date, "hours": round(line["minutes"] / 60, 2)}
        for date, line in sorted(by_date.items())
    ]


def render_html(project, rows, bill, rate, issued=None, number=None):
    lines = group(rows)
    issued = issued or datetime.now()
    first, last = lines[0]["date"], lines[-1]["date"]
    period = day(first) if first == last else "%s to %s" % (day(first), day(last))
    total_h = round(sum(l["hours"] for l in lines), 2)
    for l in lines:
        l["amount"] = round(l["hours"] * rate, 2) if rate else None
    total_amt = round(sum(l["amount"] for l in lines), 2) if rate else None
    est = any(l["est"] for l in lines)
    number = number or "%s-%s" % (project.upper(), issued.strftime("%Y%m%d"))

    def block(label, name, lines_):
        if not (name or lines_):
            return "<div></div>"
        sub = "".join("<div class='sub'>%s</div>" % e(x.strip()) for x in (lines_ or "").split("|") if x.strip())
        return "<div><div class='label'>%s</div><div class='name'>%s</div>%s</div>" % (label, e(name), sub)

    head_cols = "<th>Date</th><th>Description</th><th class='num'>Hours</th>" + ("<th class='num'>Amount</th>" if rate else "")
    body = ""
    for l in lines:
        descs = "".join("<div>%s</div>" % e(d) for d in l["descs"])
        mark = " <span class='dag'>&dagger;</span>" if l["est"] else ""
        body += ("<tr><td class='date'>%s</td><td class='desc'>%s</td><td class='num'>%.2f%s</td>%s</tr>"
                 % (day(l["date"]), descs, l["hours"], mark,
                    ("<td class='num'>$%s</td>" % format(l["amount"], ",.2f")) if rate else ""))
    totals = "<tr><td>Total hours</td><td class='num'>%.2f</td></tr>" % total_h
    if rate:
        totals += "<tr><td>Rate</td><td class='num'>$%s / hour</td></tr>" % format(rate, ",.2f")
        totals += "<tr class='due'><td>Amount due</td><td class='num'>$%s</td></tr>" % format(total_amt, ",.2f")
    notes = ""
    if est:
        notes += "<p><span class='dag'>&dagger;</span> %s</p>" % e(bill.get("estimate_note", ESTIMATE_NOTE))
    if bill.get("terms"):
        notes += "<p>%s</p>" % e(bill["terms"])

    return """<!doctype html><html><head><meta charset="utf-8"><title>Statement %s</title><style>%s</style></head><body>
<div class="head"><h1>Statement of hours</h1>
<div class="meta"><div><b>No.</b> %s</div><div><b>Issued</b> %s</div></div></div>
<div class="parties">%s%s</div>
<div class="project"><div><div class="label">Project</div><div class="name">%s</div></div>
<div style="text-align:right"><div class="label">Period</div><div class="name">%s</div></div></div>
<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>
<table class="totals">%s</table>
<div class="notes">%s</div></body></html>""" % (
        e(number), CSS, e(number), issued.strftime("%b %-d, %Y"),
        block("From", bill.get("from_name"), bill.get("from_lines")),
        block("Billed to", bill.get("to_name"), bill.get("to_lines")),
        e(bill.get("title") or project), e(period), head_cols, body, totals, notes)


def to_pdf(html_text, path):
    """weasyprint if installed, else headless Chrome. Returns the engine used."""
    try:
        from weasyprint import HTML
        HTML(string=html_text).write_pdf(path)
        return "weasyprint"
    except ImportError:
        pass
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not shutil.which(chrome) and not __import__("os").path.exists(chrome):
        raise RuntimeError("no PDF engine: install weasyprint (pip install weasyprint) or Google Chrome")
    tmp = path + ".html"
    open(tmp, "w").write(html_text)
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    "--print-to-pdf=" + path, "file://" + tmp], check=True, capture_output=True)
    __import__("os").remove(tmp)
    return "chrome"
