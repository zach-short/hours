# hours

A small command-line time tracker for freelancers. It keeps a plain CSV log, runs one timer per project,
reports weekly caps and hours owed, writes PDF statements, and can mirror your log to a Google Sheet.
It needs Python 3 and nothing else. `fzf` (menus) and `weasyprint` or Google Chrome (PDFs) are optional.

## Setup

```bash
git clone https://github.com/zach-short/hours.git
cd hours
./hours init
```

`hours init` asks for your first project, and prints the command that puts `hours` on your PATH
(a symlink to the script). Add more projects at any time:

```bash
hours project add acme acme-site acme-notes   # folders named acme-site or acme-notes also select this project
hours rate -p acme 45                         # dollars per hour
hours cap -p acme 20                          # optional weekly limit
hours setup -p acme                           # name and address printed on statements
```

## Daily use

```bash
hours start -p acme      # or run it inside a folder that belongs to the project
hours note "fixed login" # label what you are doing now
hours stop
hours add 09:00 11:30 "call with client"
hours report             # totals by project
hours owed               # unpaid hours and money
hours paid               # mark days paid
hours invoice -p acme    # PDF statement of unpaid hours
```

Run `hours` with no arguments in a terminal for a menu.

## Where your data lives

Everything personal stays next to the script and is ignored by git: `hours.csv`, `settings.json`,
`.sheet.json`, `.running/`, `invoices/`. Set `HOURS_LOG=/path/to/hours.csv` to keep it elsewhere; the
other files then live in that folder too. `settings.example.json` shows the settings format.

## Optional: Google Sheet mirror

```bash
hours sheet                      # writes sheet-script.gs containing your own random token
```

Paste `sheet-script.gs` into a Sheet (Extensions > Apps Script), deploy it as a web app, then run
`hours sheet -p acme <web app URL>`. Rows sync after each change. The token is generated per install and
the script file is ignored by git. Treat the web app URL and token as secrets.
