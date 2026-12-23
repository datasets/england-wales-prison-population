"""Read one weekly bulletin (Ministry of Justice, "Population and Capacity Briefing") into one flat row.

sheets(bytes) reads an ODS file; read_ods(bytes) gives the rows of the sheet that holds the briefing; parse(rows) turns them into a dict.
The layout has changed four times, so numbers are found by their row label and column heading, never by cell address.
Early 2011 bulletins are Word files with one table cell per line; scripts/backfill.py turns those into the same shape.
"""
import datetime, hashlib, io, re, xml.etree.ElementTree as ET, zipfile

NS = "{urn:oasis:names:tc:opendocument:xmlns:%s:1.0}"
TABLE, TEXT, OFFICE = NS % "table", NS % "text", NS % "office"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MEASURES = [("population", r"population$"), ("male", r"(male population|population in male estate)$"),
            ("female", r"(female population|population in female estate)$"),
            ("capacity", r"useable operational capacity"), ("headroom", r"headroom$"),
            ("curfew", r"(home detention curfew caseload|number under home detention curfew supervision)"),
            ("margin", r"operating margin$"), ("safeguard", r"no\. of prisoners in police cells")]
COLUMNS = [("total", r"total$|this week$"), ("prisons", r"prisons$"), ("irc", r"(noms|hmpps) operated i"),
           ("adult_male", r"adult male$"), ("women", r"female$"), ("ycs", r"ycs$")]


def sheets(body):
    """Every sheet of an ODS file as rows of cell values: {name: rows}."""
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(body)).read("content.xml"))
    out = {}
    for table in root.iter(TABLE + "table"):
        rows = []
        for tr in table.iter(TABLE + "table-row"):
            row = []
            for c in tr:
                if c.tag in (TABLE + "table-cell", TABLE + "covered-table-cell"):
                    text = "\n".join("".join(p.itertext()) for p in c.findall(TEXT + "p"))
                    n = int(c.get(TABLE + "number-columns-repeated", "1"))
                    row += [c.get(OFFICE + "value") or text] * (n if n < 50 else 1)
            rows.append(row)
        out[table.get(TABLE + "name")] = rows
    return out


def read_ods(body):
    found = [rows for rows in sheets(body).values() if any(re.search("briefing for", c, re.I) for r in rows for c in r)]
    if len(found) != 1:
        raise ValueError(f"{len(found)} sheets hold a briefing, expected 1")
    return found[0]


def a_date(text):
    """The first date in a piece of text, day first (30/12/2011, 21 December 2026, 07th Jan 2011)."""
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if m:
        return datetime.date(int(m[3]), int(m[2]), int(m[1]))
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3})[a-z]*\.?,?\s+(\d{4})", text)
    if m and m[2].lower() in MONTHS:
        return datetime.date(int(m[3]), MONTHS.index(m[2].lower()) + 1, int(m[1]))
    return None


def number(cell):
    c = cell.strip().rstrip("*").replace(",", "")
    return round(float(c)) if re.fullmatch(r"\d+(\.\d+)?", c) else None


def match(cell, table):
    c = re.sub(r"\s+", " ", cell).strip().rstrip("*").strip().lower()
    return next((name for name, pattern in table if re.match(pattern, c)), None)


def parse(rows):
    out, margins = {}, []
    block, heads = "now", {}
    for row in rows:
        cells = [(i, str(c).strip()) for i, c in enumerate(row) if str(c).strip()]
        if not cells:
            continue
        first = cells[0][1]
        text = " ".join(c for _, c in cells)
        if re.search("briefing for", first, re.I) and "title" not in out:
            out["title"] = first
            out["title_date"] = a_date(first)
            continue
        if re.search(r"on (previous|corresponding) (friday|monday)", first, re.I) and len(first) < 120:
            block, heads = ("year", {}) if "12 months ago" in first else ("past", {})
            if block == "year":
                out["year_date"] = a_date(first)
            continue
        if re.match("last (week|available)|12 months ago", first, re.I):  # "Last week | 12 months ago", or a block of its own
            when = [(i, "week" if c.lower().startswith("last") else "year", c) for i, c in cells
                    if re.match("last (week|available)|12 months ago", c, re.I)]
            split = [(i, name) for i, c in cells for name in [match(c, COLUMNS)] if name]
            if split:
                block, heads = when[0][1], dict(split)
                out[f"{block}_date"] = a_date(first)
            else:
                block, heads = "past", {i: k for i, k, _ in when}
                for _, k, c in when:
                    out[f"{k}_date"] = a_date(c)
            continue
        names = [(i, name) for i, c in cells for name in [match(c, COLUMNS)] if name]
        if names and names[0][1] == "total" and block in ("now", "week", "year"):
            heads = dict(names)
            continue
        m = re.search(r"less (\d[\d,]*) places", text)
        if m:
            margins.append(int(m[1].replace(",", "")))
        if match(first, [("margin_total", "overall estate$")]):
            margins.append(number(cells[1][1]))
        what = match(first, MEASURES)
        if not what or len(first) > 110:
            continue
        for i, name in heads.items():
            value = number(str(row[i])) if i < len(row) else None
            if value is not None:
                key = f"now_{what}_{name}" if block == "now" else f"{name}_{what}_total" if block == "past" else f"{block}_{what}_{name}"
                if key in out:
                    raise ValueError(f"{key} appears twice")
                out[key] = value
    if len(set(margins)) > 1:
        raise ValueError(f"more than one operating margin: {margins}")
    if margins:
        out["now_margin_total"] = margins[0]
    if not out.get("title_date"):
        raise ValueError("no date in the title")
    if "now_population_total" not in out or "now_capacity_total" not in out:
        raise ValueError("no total population or capacity")
    return out


PARTS = ["total", "prisons", "irc", "adult_male", "women", "ycs"]
FIELDS = ["date", "gov_uk_title", "url", "bytes", "sha256",
          *(f"now_{m}_{p}" for m in ("population", "male", "female", "capacity", "headroom") for p in PARTS),
          "now_curfew_total", "now_margin_total", "now_safeguard_total",
          *(f"{b}_{k}" for b in ("week", "year") for k in
            ("date", *(f"{m}_{p}" for m in ("population", "capacity", "headroom") for p in ("total", "adult_male", "women", "ycs")),
             "male_total", "female_total", "curfew_total", "margin_total", "safeguard_total"))]


def record(parsed, title, url, body):
    """One row of archive/bulletins.csv: every number in the bulletin, and where it came from."""
    row = {k: v for k, v in parsed.items() if k not in ("title", "title_date")}
    row.update(date=parsed["title_date"], gov_uk_title=" ".join(title.split()), url=url, bytes=len(body),
               sha256=hashlib.sha256(body).hexdigest())
    new = set(row) - set(FIELDS)
    if new:
        raise ValueError(f"unexpected figures: {sorted(new)}")
    return {k: "" if row.get(k) is None else str(row[k]) for k in FIELDS}


ANNUAL = ["edition", "url", "sha256", "year", "male", "female", "total"]


def annual_averages(body, edition, url):
    """Rows of archive/annual_average.csv from the table of yearly average prison population in the annual tables."""
    tables = [rows for rows in sheets(body).values()
              if re.search(r"prison population annual average|annual average prison population", " ".join(c for r in rows[:1] for c in r), re.I)]
    if len(tables) != 1:
        raise ValueError(f"{len(tables)} tables of the annual average, expected 1")
    rows = [[re.sub(r"\s+", " ", c).strip() for c in r] for r in tables[0]]
    head = next(r for r in rows if r and r[0] == "Year")
    col = {}
    for i, h in enumerate(head):
        col.setdefault({"males": "male", "females": "female", "male and female": "total"}.get(h.lower(), h.lower()), i)
    out = []
    for r in rows[rows.index(head) + 1:]:
        m = re.fullmatch(r"(?:Jan to Dec )?(\d{4})(?: ?\(\d\)| ?\[\w+ ?\d*\])*", r[0]) if r else None
        if m:
            out.append(dict(zip(ANNUAL, [edition, url, hashlib.sha256(body).hexdigest(), m[1],
                                         *(str(round(float(r[col[k]]))) for k in ("male", "female", "total"))])))
    if len(out) < 5:
        raise ValueError("too few years in the annual table")
    return out
