"""Build archive/bulletins.csv from every weekly bulletin since January 2011, and archive/annual_average.csv from the
last annual tables that went back to 1900. Already run; needed again only to start over (then run fetch.py).
    python3 scripts/backfill.py CACHE_FOLDER

Downloads about 800 small files one at a time with a pause (10 to 15 minutes), into a folder outside this repo,
and picks up where it stopped. Older bulletins are Excel and Word files, so this script alone needs xlrd
(pip install xlrd) and, for the Word files of 2011, textutil, which comes with macOS.
The weekly refresh is scripts/fetch.py: it reads only the newest pages and needs the standard library alone.
"""
import csv, pathlib, re, subprocess, sys, time
from html.parser import HTMLParser
import xlrd
import bulletin, gov

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ["statistics/prison-population-2011", "statistics/prison-population-2012", "statistics/prison-population-figures",
         *(f"statistics/prison-population-figures-{y}" for y in range(2014, 2022)),
         *(f"publications/prison-population-figures-{y}" for y in (2022, 2023, 2024)),
         *(f"publications/prison-population-weekly-estate-figures-{y}" for y in (2025, 2026))]
# June 2020 edition of the annual tables: the last to give the yearly average from 1900 (later ones start about ten years back)
ANNUAL_2020 = "https://assets.publishing.service.gov.uk/media/5f217621e90e071a550ad273/Population_30June2020_Annual.ods"
# files on those pages that are not weekly bulletins
OTHER = re.compile(r"monthly|annex a: changes to published home detention curfew|ad hoc release", re.I)


class Tables(HTMLParser):
    """Table rows and loose paragraphs of a Word file saved as HTML."""
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell, self.loose = [], None, None, ""

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag == "td":
            self.cell = ""
        elif tag == "p" and self.cell is None:
            self.loose = ""

    def handle_endtag(self, tag):
        if tag == "td":
            self.row.append(" ".join(self.cell.split()))
            self.cell = None
        elif tag == "tr":
            self.rows.append(self.row)
        elif tag == "p" and self.cell is None:
            self.rows.append([" ".join(self.loose.split())])

    def handle_data(self, data):
        if self.cell is None:
            self.loose += data
        else:
            self.cell += data + " "


def word(path):
    html = subprocess.run(["textutil", "-convert", "html", "-stdout", str(path)], capture_output=True, text=True, check=True).stdout
    t = Tables()
    t.feed(html[html.index("<body"):])
    rows = [[re.sub(r"^(FORMTEXT|=\S+) (?=[\d,]+$)", "", c) for c in r] for r in t.rows if any(r)]  # "=B2-e2 85,324" is a formula and its result
    if not any(c.lower() == "total" and i == 0 for r in rows for i, c in enumerate(r)):
        return rows
    # January to early 2011: one column of numbers, with rows Male, Female, police cells, TOTAL
    names = {"male": "Male population", "female": "Female population", "total": "Population"}
    out, seen = [], False
    for r in rows:
        if re.match("population on corresponding friday", r[0], re.I):
            out += [["Population and Capacity on corresponding Friday 12 months ago"], ["", "Total"]]
        elif r[0].lower() == "population" and len(r) == 1 or r[0].lower() == "population" and not any(r[1:]):
            out.append(["", "Total"])
        elif len(r[0]) < 100:
            out.append([names.get(r[0].lower(), r[0]), *r[1:]])
        else:
            out.append(r)
    return out


def excel(path):
    sheets = [[[str(c) for c in s.row_values(i)] for i in range(s.nrows)] for s in xlrd.open_workbook(path).sheets()]
    sheets = [s for s in sheets if any("briefing for" in c.lower() for r in s for c in r)]
    if len(sheets) != 1:
        raise ValueError(f"{len(sheets)} sheets hold a briefing")
    return sheets[0]


def main(cache):
    cache.mkdir(exist_ok=True)
    rows, skipped = [], []
    for page in PAGES:
        for a in gov.attachments(page):
            if OTHER.search(a["title"]):
                skipped.append(a["title"])
                continue
            ext = a["filename"].rsplit(".", 1)[1].lower()
            path = cache / f"{a['url'].split('/media/')[1].split('/')[0]}.{ext}"
            if not path.exists():
                path.write_bytes(gov.get(a["url"]))
                time.sleep(0.4)
            try:
                cells = bulletin.read_ods(path.read_bytes()) if ext == "ods" else excel(path) if ext == "xls" else word(path)
                rows.append(bulletin.record(bulletin.parse(cells), a["title"], a["url"], path.read_bytes()))
            except Exception as e:  # noqa: BLE001 - name the file, then stop
                raise SystemExit(f"backfill: {a['title']}: {a['url']}: {e!r}")
        print(page, len(rows), flush=True)
    rows.sort(key=lambda r: (r["date"], r["url"]))
    with open(ROOT / "archive" / "bulletins.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, bulletin.FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(ROOT / "archive" / "annual_average.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, bulletin.ANNUAL, lineterminator="\n")
        w.writeheader()
        w.writerows(bulletin.annual_averages(gov.get(ANNUAL_2020), "2020", ANNUAL_2020))
    print(len(rows), "bulletins; other files:", sum("onthly" not in t for t in skipped), [t for t in skipped if "onthly" not in t])


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
