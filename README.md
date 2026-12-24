# hours

`hours` is a command-line time tracker for freelancers. It stores entries in a plain CSV, tracks one timer per project, reports totals and unpaid hours, and can create PDF statements.

## Setup

Requires Python 3. Clone the repository and initialize your log.

```bash
git clone https://github.com/zach-short/hours.git
cd hours
./hours init
```

Initialization asks for a project and prints how to put the command on your PATH.

## Daily use

```bash
hours start -p acme
hours note "fixed login"
hours stop
hours report
hours owed
hours invoice -p acme
```

Run `hours` without arguments for the menu. Personal logs and settings are stored beside the script and ignored by git. Set `HOURS_LOG` to move them to another folder.

[Rates, statements and backups](REFERENCE.md)
