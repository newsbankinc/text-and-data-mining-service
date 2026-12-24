"""Generate the invented data behind ``connect(demo=True)`` for both client packages.

    python tools/make_demo_data.py

Nothing here comes from the NewsBank corpus: the papers, people, companies, storm and article
text are all made up in this file. Only the city, state and region names are real. The output has
the same columns and types as the live tables, so a query written against the demo also runs on
the real data. Output is written twice, because each package has to carry its own copy:

    src/python/newsbank_tdm/demo_data/    src/r/inst/demo_data/
"""
import datetime as dt
import math
import random
import re
import shutil
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = [ROOT / "src/python/newsbank_tdm/demo_data", ROOT / "src/r/inst/demo_data"]
START, DAYS = dt.date(1992, 8, 17), 21
STOPWORDS = set((ROOT / "docs/stopwords.txt").read_text().split())
rng = random.Random(1992)

# -- publications ------------------------------------------------------------------------
SA, WSC, ESC, MA, NE, ENC, WNC, MT, PAC = (
    "South Atlantic", "West South Central", "East South Central", "Middle Atlantic", "New England",
    "East North Central", "West North Central", "Mountain", "Pacific",
)
PLACES = [  # city, state, county, region
    ("Miami", "FL", "Miami-Dade", SA), ("Naples", "FL", "Collier", SA), ("Tampa", "FL", "Hillsborough", SA),
    ("Orlando", "FL", "Orange", SA), ("Fort Myers", "FL", "Lee", SA), ("Savannah", "GA", "Chatham", SA),
    ("Charleston", "SC", "Charleston", SA), ("Raleigh", "NC", "Wake", SA), ("Richmond", "VA", "", SA),
    ("New Orleans", "LA", "Orleans", WSC), ("Baton Rouge", "LA", "East Baton Rouge", WSC),
    ("Lafayette", "LA", "Lafayette", WSC), ("Houston", "TX", "Harris", WSC), ("Dallas", "TX", "Dallas", WSC),
    ("Tulsa", "OK", "Tulsa", WSC), ("Mobile", "AL", "Mobile", ESC), ("Jackson", "MS", "Hinds", ESC),
    ("Nashville", "TN", "Davidson", ESC), ("Louisville", "KY", "Jefferson", ESC),
    ("Albany", "NY", "Albany", MA), ("Buffalo", "NY", "Erie", MA), ("Trenton", "NJ", "Mercer", MA),
    ("Harrisburg", "PA", "Dauphin", MA), ("Hartford", "CT", "Hartford", NE), ("Worcester", "MA", "Worcester", NE),
    ("Concord", "NH", "Merrimack", NE), ("Dayton", "OH", "Montgomery", ENC), ("Toledo", "OH", "Lucas", ENC),
    ("Akron", "OH", "Summit", ENC), ("Peoria", "IL", "Peoria", ENC), ("Lansing", "MI", "Ingham", ENC),
    ("Madison", "WI", "Dane", ENC), ("Omaha", "NE", "Douglas", WNC), ("Wichita", "KS", "Sedgwick", WNC),
    ("Duluth", "MN", "St. Louis", WNC), ("Boise", "ID", "Ada", MT), ("Denver", "CO", "Denver", MT),
    ("Tucson", "AZ", "Pima", MT), ("Fresno", "CA", "Fresno", PAC), ("Sacramento", "CA", "Sacramento", PAC),
    ("Spokane", "WA", "Spokane", PAC), ("Eugene", "OR", "Lane", PAC),
]
MASTHEADS = ["Gazette", "Courier", "Ledger", "Beacon", "Tribune", "Observer", "Dispatch"]


def make_locations():
    rows = []

    def add(name, city, state, country, county, continent, region, pid=None):
        pid = pid or f"DEMO{len(rows) + 1:012d}"
        rows.append((pid, "English", name, city, state, country, county, continent, region))
        return pid

    for i, (city, state, county, region) in enumerate(PLACES):
        add(f"{city} Demo {MASTHEADS[i % 7]} ({state})", city, state, "USA", county, "North America", region)
    for name in ("National Demo Daily", "Demo Wire Report", "Demo Business Weekday"):
        add(name, "", "National", "USA", "", "North America", "")
    add("Halifax Demo Courier (Canada)", "Halifax", "Nova Scotia", "Canada", "", "North America", "")
    add("Leeds Demo Observer (England)", "Leeds", "", "England", "", "Europe/UK", "")
    # As in the live table, a publication can have more than one row (a name variant here).
    add("Miami Demo Gazette, The (FL)", "Miami", "FL", "USA", "Miami-Dade", "North America", SA, rows[0][0])
    return pd.DataFrame(rows, columns=[
        "publisher_id", "language", "paper_name", "city", "state", "country", "county", "Continent", "Region"])


# -- how much coverage each story gets ---------------------------------------------------
# Storm: hits Florida on Aug 25, Louisiana on Aug 27, then weakens inland.
ARRIVAL = {"FL": 8, "GA": 9, "SC": 9, "LA": 10, "MS": 10, "AL": 10, "TX": 11, "TN": 12, "KY": 13, "NC": 11, "VA": 13}
PEAK = {"FL": .42, "LA": .38, "MS": .24, "AL": .22, "GA": .15, "TX": .13, "SC": .13, "TN": .12, "National": .17}


def storm_share(state, day):
    arrive, peak = ARRIVAL.get(state, 9 if state == "National" else 12), PEAK.get(state, .06)
    if day < arrive:
        return .008 + peak * .45 * math.exp(-(arrive - day) / 1.1)
    return .008 + peak * (.4 + .6 * math.exp(-(day - arrive) / 6))


# Factory closing: an Ohio story from Aug 19 that goes national around Aug 31.
def factory_share(state, day):
    if state == "OH":
        return .01 if day < 2 else .22
    ramp = 1 / (1 + math.exp(-(day - 14) / 1.2))
    return .006 + ramp * (.12 if state == "National" else .05)


# -- article text --------------------------------------------------------------------------
# [slot:LABEL] is filled from the article's context and recorded as an entity; [=text:LABEL] is literal.
FIRST = "Alma Bertrand Carla Desmond Edwin Fiona Gordon Harriet Ivan Joyce Leland Marta Nolan Opal Rosa Silas".split()
LAST = "Abernall Brockhurst Castellane Dunmorrow Ellingsby Farrowgate Hollenbeck Kestrelman Lindqvale Marchbanks Oakhollow Pennywhistler Ravensdale Thistleton Wexcombe".split()
ORGS = ["Tidewell Relief Fund", "Harborlight Shelter Network", "Northgate Institute", "Civic Data League"]
STORM = "Hurricane Marlow"
LEADS = {
    "storm": {
        "before": ["Forecasters said [storm:EVENT] could reach the [=Gulf Coast:LOC] by [weekday:DATE], and officials in [city:GPE] watched the hurricane closely.",
                   "Shoppers in [city:GPE] lined up for plywood and water on [weekday:DATE] as a hurricane gathered strength offshore."],
        "after": ["[storm:EVENT] left thousands without power, and crews from [city:GPE] joined the hurricane recovery on [weekday:DATE].",
                  "Families displaced by the hurricane began returning home on [weekday:DATE], officials told reporters in [city:GPE].",
                  "Donations for hurricane victims filled a warehouse in [city:GPE] on [weekday:DATE].",
                  "Insurance adjusters said claims from [storm:EVENT], the strongest hurricane of the season, could take months to settle."],
    },
    "factory": ["[=Brightwell Motors:ORG] said it will close its [=Dayton:GPE] factory, ending [n:CARDINAL] jobs.",
                "Workers at the [=Brightwell Motors:ORG] factory in [=Dayton:GPE] gathered on [weekday:DATE] to hear about severance pay.",
                "Suppliers in [city:GPE] are bracing for lost orders after the [=Brightwell Motors:ORG] factory closing in [=Ohio:GPE]."],
    "schools": ["The [city:GPE] school board voted [weekday:DATE] to add [n:CARDINAL] classroom seats before the new term."],
    "council": ["The [city:GPE] city council approved a [money:MONEY] budget on [weekday:DATE] after a long debate."],
    "sports": ["The [city:GPE] high school team won its opening game on [weekday:DATE], led by junior [person:PERSON]."],
    "business": ["A family bakery in [city:GPE] will open a [=second:ORDINAL] shop, owner [person:PERSON] said [weekday:DATE]."],
    "health": ["Doctors in [city:GPE] urged parents to schedule checkups early, citing a busy autumn ahead."],
    "arts": ["A summer concert series in [city:GPE] closed on [weekday:DATE] with a crowd of [n:CARDINAL]."],
    "weather": ["[city:GPE] can expect clear skies and mild evenings through [weekday:DATE], forecasters said."],
}
BODY = {
    "storm": ["Volunteers with the [org:ORG] handed out meals and blankets at a downtown shelter.",
              "Winds tore roofs from homes and pushed water across coastal roads.",
              "\"We have rebuilt before, and we will do it again,\" said [person:PERSON], a longtime resident.",
              "Emergency managers asked people to stay off flooded streets until crews finish inspections.",
              "Relief groups said they had raised [money:MONEY] for repairs.",
              "Utility crews expect to restore electricity to most neighborhoods within [n:CARDINAL] hours."],
    "factory": ["The plant has built delivery vans since [=1951:DATE].",
                "\"My father worked on this line, and so did I,\" said [person:PERSON], a welder.",
                "Union leaders said they would press the company for retraining money.",
                "Economists at the [=Northgate Institute:ORG] said the closing could cost the region [money:MONEY] a year.",
                "Local officials are looking for a buyer to keep the building open."],
    "other": ["[person:PERSON] said the plan had been discussed for more than a year.",
              "Neighbors who attended said they were pleased with the turnout.",
              "The project is expected to cost about [money:MONEY].",
              "A spokeswoman for the [org:ORG] said more details would follow next month.",
              "Organizers thanked the many volunteers who gave their time.",
              "Residents can comment at a public meeting on [weekday:DATE].",
              "Parking will be limited, so visitors were encouraged to arrive early.",
              "Officials described the results as encouraging but said work remains."],
}
BODY["other"] += ["It is the kind of news that people here talk about over coffee.",
                  "Similar efforts are under way in [n:CARDINAL] other towns."]
SLOT = re.compile(r"\[(=?)([^:\]]+):([A-Z_]+)\]")
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


def write_article(topic, city, date, day, arrive):
    ctx = {"city": city or "Washington", "storm": STORM, "weekday": WEEKDAYS[date.weekday()],
           "person": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "org": rng.choice(ORGS),
           "n": str(rng.randrange(20, 900, 10)), "money": f"${rng.randrange(2, 95)} million"}
    leads = LEADS[topic]
    if topic == "storm":
        leads = leads["before" if day < arrive else "after"]
    body = BODY.get(topic, BODY["other"])
    sentences = [rng.choice(leads)] + rng.sample(body, k=rng.randint(3, len(body)))
    entities = []

    def fill(m):
        text = m[2] if m[1] else ctx[m[2]]
        entities.append({"text": text, "label": m[3]})
        return text

    text = " ".join(SLOT.sub(fill, s) for s in sentences)
    # Same three steps as the live data: lowercase, split on whitespace, drop exact stopwords.
    tokens = [t for t in text.lower().split() if t not in STOPWORDS]
    return "[Demo article] " + text[:280].rsplit(" ", 1)[0] + " ...", tokens, entities


def make_articles(locations):
    rows, other = [], [t for t in LEADS if t not in ("storm", "factory")]
    papers = locations.drop_duplicates("publisher_id")
    for day in range(DAYS):
        date = START + dt.timedelta(days=day)
        for p in papers.itertuples():
            size = 20 if p.state == "National" else 11
            size *= {5: .7, 6: 1.3}.get(date.weekday(), 1)
            storm, factory = storm_share(p.state, day), factory_share(p.state, day)
            for _ in range(max(3, round(rng.gauss(size, 2)))):
                r = rng.random()
                topic = "storm" if r < storm else "factory" if r < storm + factory else rng.choice(other)
                arrive = ARRIVAL.get(p.state, 9)
                snippet, tokens, entities = write_article(topic, p.city, date, day, arrive)
                n = len(rows) + 1
                rows.append((f"DEMO{n:012d}", p.publisher_id, f"demo-{n}", "DEMO", p.paper_name, snippet,
                             tokens, entities, dt.datetime(2026, 12, 1), None, "insert", date))
    return pd.DataFrame(rows, columns=[
        "nb_internal_id", "publisher_id", "publisher_internal_id", "nb_internal_dataset", "paper_name",
        "snippet", "tokenized", "entities", "__START_AT", "__END_AT", "_change_type", "article_date"])


def main():
    locations = make_locations()
    articles = make_articles(locations)
    con = duckdb.connect()
    con.execute("SET threads TO 1")  # keeps the row order, and so the files, reproducible
    con.register("loc", locations)
    con.register("art", articles)
    first, *rest = OUT
    shutil.rmtree(first, ignore_errors=True)
    first.mkdir(parents=True)
    con.execute(f"COPY loc TO '{first / 'locations.parquet'}' (FORMAT parquet, COMPRESSION zstd)")
    # One folder per day, like the live table; article_date comes from the folder name.
    for date in sorted(articles["article_date"].unique()):
        folder = first / "articles" / f"article_date={date}"
        folder.mkdir(parents=True)
        con.execute(f"""
            COPY (SELECT * EXCLUDE (article_date) REPLACE (
                    CAST(__START_AT AS TIMESTAMP) AS __START_AT, CAST(NULL AS TIMESTAMP) AS __END_AT,
                    CAST(entities AS STRUCT("text" VARCHAR, "label" VARCHAR)[]) AS entities)
                  FROM art WHERE article_date = DATE '{date}')
            TO '{folder / 'part-0.parquet'}' (FORMAT parquet, COMPRESSION zstd)""")
    for other in rest:
        shutil.rmtree(other, ignore_errors=True)
        shutil.copytree(first, other)
    size = sum(f.stat().st_size for f in first.rglob("*.parquet"))
    print(f"{len(articles):,} articles, {len(locations)} location rows, {size / 1e6:.1f} MB per package")


if __name__ == "__main__":
    main()
