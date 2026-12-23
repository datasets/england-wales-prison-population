"""Add new weekly bulletins, and the newest annual table, to archive/.
    python3 scripts/fetch.py        (standard library only)

Reads this year's gov.uk page of weekly prison population figures (in January, last year's too), and downloads only the
bulletins not yet in archive/bulletins.csv: one small ODS file a week. The history since 2011 came from about 800 such
files through scripts/backfill.py and is kept as parsed rows, with the address and sha256 of each file.
A corrected bulletin arrives as a new file for a date we already have; it replaces the old row if gov.uk dropped the old file.
Also reads the yearly average population from the annual tables published each July.
"""
import csv, datetime, json, pathlib, re, time
import bulletin, gov

ARCHIVE = pathlib.Path(__file__).resolve().parent.parent / "archive"
WEEKLY = "publications/prison-population-weekly-estate-figures-{}"
ANNUAL = "statistics/offender-management-statistics-quarterly-january-to-march-{}"


def stop(msg):
    raise SystemExit(f"fetch: {msg}")


def read(name):
    with open(ARCHIVE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(name, fields, rows):
    with open(ARCHIVE / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


today = datetime.date.today()
rows = {r["date"]: r for r in read("bulletins.csv")}
known = {r["url"] for r in rows.values()}
pages, listed, added = [], {}, []
for year in ([today.year - 1] if today.month == 1 else []) + [today.year]:
    files = gov.attachments(WEEKLY.format(year))
    if files is None:
        if today > datetime.date(year, 1, 21):
            stop(f"no page {WEEKLY.format(year)}: the address may have changed; look for it on gov.uk and update WEEKLY")
        continue
    pages.append(gov.API + WEEKLY.format(year))
    listed.update({a["url"]: a["title"] for a in files if not re.search("monthly|ad hoc|annex", a["title"], re.I)})
if not listed:
    stop("no weekly bulletins listed")

for url, title in listed.items():
    if url in known:
        continue
    time.sleep(1)
    body = gov.get(url)
    try:
        row = bulletin.record(bulletin.parse(bulletin.read_ods(body)), title, url, body)
    except Exception as e:  # noqa: BLE001 - name the file, then stop
        stop(f"{title}: {url}: {e!r}")
    date = datetime.date.fromisoformat(row["date"])
    if not 0 <= (today - date).days < 400:
        stop(f"{title}: the file says {date}")
    if row["date"] in rows and rows[row["date"]]["url"] in listed:
        stop(f"{title}: gov.uk lists two files dated {date}; one is mislabelled")
    print(("corrected: " if row["date"] in rows else "new: ") + row["date"], url)
    rows[row["date"]] = row
    added.append(url)
write("bulletins.csv", bulletin.FIELDS, [rows[d] for d in sorted(rows)])

annual = read("annual_average.csv")
for year in (today.year, today.year - 1):
    files = [a for a in gov.attachments(ANNUAL.format(year)) or [] if re.match("annual prison population", a["title"], re.I)]
    if files:
        pages.append(gov.API + ANNUAL.format(year))
        if files[0]["url"] not in {r["url"] for r in annual}:
            new = bulletin.annual_averages(gov.get(files[0]["url"]), str(year), files[0]["url"])
            annual = [r for r in annual if r["edition"] != str(year)] + new
            write("annual_average.csv", bulletin.ANNUAL, annual)
            print("new annual table:", files[0]["url"])
        break
else:
    stop("no annual prison population tables found for this year or last")

newest = rows[max(rows)]
files = [{"name": f"weekly bulletin {newest['date']}", "url": newest["url"], "bytes": int(newest["bytes"]), "sha256": newest["sha256"]}]
files += [{"name": f"annual tables {e}", "url": u, "sha256": s} for e, u, s in dict.fromkeys((r["edition"], r["url"], r["sha256"]) for r in annual)]
(ARCHIVE / "sources.json").write_text(json.dumps(
    {"retrieved": today.isoformat(), "userAgent": gov.UA, "pages": pages, "files": files,
     "note": "Address, size and sha256 of every weekly bulletin are in bulletins.csv."}, indent=2) + "\n")
print(f"{len(rows)} bulletins, {len(added)} new; newest {newest['date']}")
