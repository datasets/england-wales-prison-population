"""Build data/*.csv from the parsed bulletins and annual tables that scripts/fetch.py keeps in archive/.
    python3 scripts/build.py        (standard library only)

weekly.csv: one row per week since January 2010. Fridays to 20 October 2023, Mondays since 23 October 2023.
fridays_2023_2024.csv: the Friday figures first published for the year that weekly.csv shows on Mondays.
yearly.csv: average number of people in prison in each year since 1900.

Each bulletin also repeats the figures of a week and of 12 months earlier. Those comparisons fill weeks with no bulletin
of their own on gov.uk: all of 2010, seven weeks since, and the Mondays before the Ministry moved its bulletin to Mondays.
They also serve as a check: a figure repeated later must be within 100 of the first, apart from the few in REVISED.
Stops if parts do not add up, a date falls on another weekday, more than three weeks are missing, spare places
do not match the Ministry's own "headroom", or the weekly and yearly figures drift apart.
"""
import collections, csv, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIRST_MONDAY = "2023-10-23"       # earliest Monday with a published figure
MONDAY_BULLETINS = "2024-10-21"   # first bulletin for a Monday
WRONG_DATE = {"2011-11-05": "2011-11-04"}  # headed 5 November, a Saturday; the bulletin of 2 November 2012 repeats its figures for the Friday
NO_MALE = {("2011-09-02", "year")}  # its figures for 3 September 2010: male and female do not add up to the total, so male is left blank
# its youth capacity for 13 November 2023 reads 154, the spare places; 600 is what makes the parts add up, and what the weeks around it say
SLIP = {("2024-11-11", "year"): ("year_capacity_ycs", "154", "600")}
# (date, figure) pairs known to be repeated differently in a later bulletin; we keep the first published figure
REVISED = {("2011-05-06", "capacity"), ("2011-10-07", "capacity"), ("2016-08-19", "population"), ("2016-08-19", "male"),
           ("2016-08-19", "female"), ("2017-01-20", "population"), ("2017-01-20", "male"), ("2017-01-27", "female"),
           ("2020-06-26", "population"), ("2020-06-26", "male"), ("2021-11-19", "capacity"), ("2022-08-26", "male")}


def stop(msg):
    raise SystemExit(f"build: {msg}")


def day(text, back=0):
    return str(datetime.date.fromisoformat(text) - datetime.timedelta(days=back))


def read(name):
    with open(ROOT / "archive" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def figures(r, block):
    """The figures one bulletin gives for one date. Male means men and boys: adult men plus the youth estate."""
    column, wrong, right = SLIP.get((r["date"], block), (None, None, None))
    if column and r[column] == wrong:
        r = r | {column: right}
    g = lambda k: int(r[k]) if r.get(k) else None
    new = f"{block}_population_adult_male"
    f = {"population": g(f"{block}_population_total"), "capacity": g(f"{block}_capacity_total"), "margin": g(f"{block}_margin_total"),
         "headroom": g(f"{block}_headroom_total")}
    if f["population"] is None or f["capacity"] is None:
        return None
    if r[new]:
        f |= {"adult_male": g(new), "female": g(f"{block}_population_women"), "youth": g(f"{block}_population_ycs"),
              "capacity_adult_male": g(f"{block}_capacity_adult_male"), "capacity_female": g(f"{block}_capacity_women"),
              "capacity_youth": g(f"{block}_capacity_ycs")}
        f["male"] = f["adult_male"] + f["youth"]
        if f["capacity_adult_male"] + f["capacity_female"] + f["capacity_youth"] != f["capacity"]:
            stop(f"{r['date']} {block}: capacity does not add up")
    else:
        f |= {"male": g(f"{block}_male_total"), "female": g(f"{block}_female_total")}
        if block == "now":
            f |= {"irc": g("now_population_irc"), "capacity_irc": g("now_capacity_irc")}
    if (r["date"], block) in NO_MALE:
        f["male"] = None
    elif abs(f["male"] + f["female"] - f["population"]) > 1:
        stop(f"{r['date']} {block}: men and women do not add up to the total")
    if f["headroom"] is not None and f["headroom"] != f["capacity"] - f["population"]:
        stop(f"{r['date']} {block}: headroom is not capacity less population")
    if not 60_000 < f["population"] < 110_000 or not 70_000 < f["capacity"] < 120_000:
        stop(f"{r['date']} {block}: implausible figures {f}")
    return f


own, later, urls = {}, {}, {}
bulletins = read("bulletins.csv")
for r in bulletins:
    date = WRONG_DATE.get(r["date"], r["date"])
    if date in own:
        stop(f"two bulletins for {date}")
    own[date], urls[date] = figures(r, "now"), r["url"]
    if own[date] is None:
        stop(f"{date}: no figures")
repeats = 0
for r in bulletins:
    date = WRONG_DATE.get(r["date"], r["date"])
    for block, back in (("week", 7), ("year", 364)):
        f = figures(r, block)
        if f is None:
            continue
        then = r[f"{block}_date"] or day(date, back)
        first = own.get(then) or later.get(then)
        if first is None:
            later[then], urls[then] = f, r["url"]
            continue
        for k in ("population", "capacity", "male", "female", "youth", "adult_male"):
            if first.get(k) is not None and f.get(k) is not None:
                repeats += 1
                if first[k] != f[k] and (then, k) not in REVISED:
                    (stop if abs(first[k] - f[k]) > 100 else print)(f"{then}: {k} was {first[k]}, but the bulletin of {date} says {f[k]}; check, then add it to REVISED")
print(f"{len(own)} bulletins; {repeats} figures repeated in a later bulletin, {len(REVISED)} of them known to differ")


def margin(date):
    """A comparison seldom gives the operating margin: use the bulletins either side when they agree."""
    before, after = max((d for d in own if d < date), default=None), min((d for d in own if d > date), default=None)
    if before and after and own[before]["margin"] == own[after]["margin"]:
        return own[before]["margin"]


HEAD = ["date", "population", "usable_capacity", "spare_places", "operating_margin", "male", "female", "adult_male",
        "youth_estate", "usable_capacity_adult_male", "usable_capacity_female", "usable_capacity_youth_estate",
        "removal_centre_population", "removal_centre_capacity", "from_later_bulletin", "bulletin_url"]


def line(date):
    f, repeated = own.get(date) or later[date], date not in own
    m = f["margin"] if f["margin"] is not None else margin(date) if repeated else stop(f"{date}: no operating margin")
    values = [f["population"], f["capacity"], f["capacity"] - f["population"], m, f["male"], f["female"],
              *(f.get(k) for k in ("adult_male", "youth", "capacity_adult_male", "capacity_female", "capacity_youth", "irc", "capacity_irc"))]
    return [date, *("" if v is None else v for v in values), "yes" if repeated else "no", urls[date]]


def write(name, header, rows):
    with open(ROOT / "data" / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows, {rows[0][0]} to {rows[-1][0]}")


dates = sorted(set(own) | set(later))
weekly = [d for d in dates if d < FIRST_MONDAY or datetime.date.fromisoformat(d).weekday() == 0]
fridays = [d for d in dates if d >= FIRST_MONDAY and d not in weekly]
for d in weekly:
    if datetime.date.fromisoformat(d).weekday() != (4 if d < FIRST_MONDAY else 0):
        stop(f"{d} is on an unexpected weekday; if the Ministry changed its day, decide how to join the series")
if any(d >= MONDAY_BULLETINS for d in fridays):
    stop(f"a figure not for a Monday since the bulletins moved to Mondays: {fridays[-1]}")
for a, b in zip(weekly, weekly[1:]):
    if day(b, 21) > a:
        stop(f"more than two weeks missing between {a} and {b}")

(ROOT / "data").mkdir(exist_ok=True)
write("weekly.csv", HEAD, [line(d) for d in weekly])
write("fridays_2023_2024.csv", HEAD[:7] + HEAD[-1:], [line(d)[:7] + line(d)[-1:] for d in fridays])

years = {}
for r in sorted(read("annual_average.csv"), key=lambda r: r["edition"]):  # the newest edition wins
    y, new = r["year"], [int(r[k]) for k in ("total", "male", "female")]
    if abs(new[1] + new[2] - new[0]) > 1:
        stop(f"{y}: men and women do not add up to the yearly average")
    if y in years and abs(years[y][0] - new[0]) > 100:
        stop(f"{y}: the yearly average changed from {years[y][0]} to {new[0]}")
    years[y] = new
if sorted(years) != [str(y) for y in range(1900, 1900 + len(years))]:
    stop("a year is missing from the yearly averages")
by_year = collections.defaultdict(list)
for d in weekly:
    by_year[d[:4]].append((own.get(d) or later[d])["population"])
for y, v in by_year.items():
    if y in years and abs(sum(v) / len(v) / years[y][0] - 1) > 0.01:
        stop(f"{y}: weekly figures average {sum(v) / len(v):.0f}, the yearly table says {years[y][0]}")
write("yearly.csv", ["year", "population", "male", "female", "female_percent"],
      [[y, *v, f"{100 * v[2] / v[0]:.1f}"] for y, v in sorted(years.items())])
