# Dataset Reference

The TDM corpus is a table (`tdm_gold_external`) of news article records, plus a small lookup table
of [publication locations](#publication-locations). Each row of the articles table is one article,
with pre-computed text-mining features so you can start analyzing without running your own NLP
pipeline.

- **Format:** Parquet files, partitioned by `article_date` (one folder per day).
- **Coverage:** `article_date` from 1959-05-01 to the present, with new articles added daily. Some
  rows are dated in the future, for scheduled content such as upcoming events.
- **Scale:** over 1 billion rows (over 2 TB compressed), updated daily; a single busy day holds about 200,000 articles. See
  [How big is the data?](getting-started.md#how-big-is-the-data) for per-file and per-day sizes.
- **Access:** read-only over HTTPS with a bearer token. See [Getting started](getting-started.md).

## Columns

| # | Column | Type | Description |
|---|--------|------|-------------|
| 0 | `nb_internal_id` | string | Unique article identifier internal to NewsBank. |
| 1 | `publisher_id` | string | Unique ID of the publisher. |
| 2 | `publisher_internal_id` | string | The publisher's own ID for the document. |
| 3 | `nb_internal_dataset` | string | Label of the NewsBank dataset the article belongs to. |
| 4 | `paper_name` | string | Name of the newspaper or publication source. |
| 5 | `snippet` | string | A short excerpt of the article text. **Not** the text that `tokenized` and `entities` were built from (see below). |
| 6 | `tokenized` | array of string | Lowercased, stopword-filtered tokens of the article. |
| 7 | `entities` | array of struct(`text`, `label`) | Named entities extracted from the article. |
| 8 | `__START_AT` | timestamp | When this version of the record became current. |
| 9 | `__END_AT` | timestamp | End of validity for this version. Currently always null. |
| 10 | `_change_type` | string | `insert` or `update_postimage` (see [Updates and duplicates](#updates-and-duplicates)). |
| 11 | `article_date` | date | Publication date of the article. Also the partition key. |

`tokenized` and `entities` are native Parquet arrays, **not** JSON strings. In DuckDB use them
directly (`UNNEST(tokenized)`, `list_contains(tokenized, 'word')`, `e.label`). In pandas they
arrive as array-valued `object` columns, and in R as list columns.

> **Snippet vs. full text.** `tokenized` and `entities` are derived from the full article text,
> which is not distributed. `snippet` is only a short excerpt, so you cannot reproduce either
> column from it. Expect a median of about 160 tokens per article, ranging from none (some
> records have no body text) to tens of thousands.

## Tokenization

`tokenized` is produced by:

1. Lowercasing the text.
2. Splitting on whitespace.
3. Removing tokens that exactly match a stopword (list below).

That is all. In particular:

- **Punctuation is kept.** Tokens look like `thursday,`, `meeting.`, `"inter`, `2–1` or `$600,000.`.
  Because stopwords are matched exactly, a stopword with attached punctuation (`the,` or `"the`) is
  **not** removed. Strip punctuation yourself if you need clean words, e.g. in SQL
  `regexp_replace(token, '^\W+|\W+$', '', 'g')`.
- **Contractions are kept** (`don't`, `it's`, `i'm`), and so are tokens such as `s` and `t`.
- **Numbers are kept**, as are standalone symbols such as `--`, `-` and `:`.
- **No stemming or lemmatization.** `student` and `students` are different tokens.
- **Order and repeats are preserved,** so you can count term frequency directly.

### Stopwords

125 English stopwords are removed. The full list is in [stopwords.txt](stopwords.txt):

```
a about above after again against all am an and any are as at be because been before being
below between both but by cannot could did do does doing down during each few for from further
had has have having he her here hers herself him himself his how i if in into is it its itself
let me more most my myself no nor not of off on once only or other our ours ourselves out over
own same she should so some such than that the their theirs them themselves then there these
they this those through to too under until up very was we were what when where which while who
whom why will with would you your yours yourself yourselves
```

Words you might expect to be on the list but are **kept**: `can`, `just`, `now`, `also`, `may`,
`one`, `said`, `new`, `many`, `much`, `every`, `per`, `even`, `never`, `always`.

To prepare your own text the same way as `tokenized`, load the list and apply the same three steps.
In Python:

```python
import pandas as pd

url = "https://raw.githubusercontent.com/newsbankinc/text-and-data-mining-service/main/docs/stopwords.txt"
stopwords = set(pd.read_csv(url, header=None)[0])

text = "The mayor said the budget would pass on Thursday, after a long debate."
[word for word in text.lower().split() if word not in stopwords]
# ['mayor', 'said', 'budget', 'pass', 'thursday,', 'long', 'debate.']
```

In R:

```r
url <- "https://raw.githubusercontent.com/newsbankinc/text-and-data-mining-service/main/docs/stopwords.txt"
stopwords <- readLines(url)

text <- "The mayor said the budget would pass on Thursday, after a long debate."
words <- strsplit(tolower(text), "\\s+")[[1]]
words[!words %in% stopwords]
# "mayor" "said" "budget" "pass" "thursday," "long" "debate."
```

## Entities

`entities` is a list of `{text, label}` structs extracted with [spaCy](https://spacy.io/) using
the `en_core_web_sm` model. `text` keeps the original casing and spacing from the article, and
the same entity can appear more than once in an article, so count distinct values if you want
"articles mentioning X" rather than "mentions of X".

Labels follow spaCy's OntoNotes scheme; all 18 appear in the data:

| Label | Meaning | Label | Meaning |
|-------|---------|-------|---------|
| `PERSON` | People, including fictional | `MONEY` | Monetary values |
| `NORP` | Nationalities, religious or political groups | `QUANTITY` | Measurements |
| `FAC` | Buildings, airports, highways, bridges | `ORDINAL` | "first", "second" |
| `ORG` | Companies, agencies, institutions | `CARDINAL` | Numerals not covered by another type |
| `GPE` | Countries, cities, states | `PERCENT` | Percentages |
| `LOC` | Non-GPE locations, mountains, bodies of water | `DATE` | Absolute or relative dates or periods |
| `PRODUCT` | Objects, vehicles, foods | `TIME` | Times smaller than a day |
| `EVENT` | Named hurricanes, battles, sports events | `LAW` | Named documents made into laws |
| `WORK_OF_ART` | Titles of books, songs | `LANGUAGE` | Any named language |

`en_core_web_sm` is a small, fast model. It makes mistakes, particularly on historical text,
headlines and sports team names (for example a club may be tagged `PERSON`). Treat entity counts
as a strong signal, not ground truth, and normalize surface forms (`Trump` vs. `Donald Trump`)
for your own analysis.

## Updates and duplicates

The table is a change feed, so a small share of articles appear more than once:

- `_change_type = 'update_postimage'` rows are the updated version of an existing article.
- A few `insert` rows are repeated with identical content and a later `__START_AT`.

In a one-day check (2020-03-11), 93 of 202,904 rows (about 0.05%) shared an ID with another row.
Keep only the newest version of each article when you need one row per article:

```sql
SELECT * FROM tdm_data
QUALIFY row_number() OVER (PARTITION BY nb_internal_id ORDER BY __START_AT DESC) = 1
```

## Publication locations

`tdm_gold_publication_locations` is a small table of publications and where each one is
based. Use it to find publishers by location, then use their `publisher_id` values, along with a
date window, to limit what you pull from the corpus. The client packages load it as
`tdm_locations`.

- **Size:** about 15,000 rows, one per publication (with a few repeats), in one small file.
- **Link to articles:** `publisher_id`, present in both tables.
- **Dates:** none. `scope()` does not affect it.
- **Endpoint:** `https://tdm.newsbank.io/gold2/tdm_gold_publication_locations/` (note `gold2`; articles
  are under `gold`). The same token covers both tables.

| Column | Type | Description |
|--------|------|-------------|
| `publisher_id` | string | Unique ID of the publisher. Matches `publisher_id` in the articles table. |
| `language` | string | Language of the publication. Currently always `English`. |
| `paper_name` | string | Name of the newspaper or publication source. |
| `city` | string | City. Blank for about 19% of rows. |
| `state` | string | 2-letter code for US states (`FL`), full name elsewhere (`Ontario`, `New South Wales`). `National` for US publications not tied to a state. Often blank outside the US. |
| `country` | string | Country. The US is `USA`. The UK is split into `England`, `Scotland`, `Wales`, `Northern Ireland` and `UK Sources`. Always filled in. |
| `county` | string | County. May list several, separated by commas. Blank for about 38% of rows. |
| `Continent` | string | One of `North America`, `Europe/UK`, `Asia`, `Australia/Oceania`, `Middle East`, `Africa`, `South America`. |
| `Region` | string | US region, such as `South Atlantic` or `New England`. Blank outside the US. |

Missing values are empty strings (`''`), not nulls, so test with `state <> ''`.

About 50 publications have more than one row, usually because of a name variant or a different
place or county, so de-duplicate the IDs you collect.

Treat this table as a lookup list, not something to join. Get the IDs first, then filter `tdm_data`
with `publisher_id IN ('ID1', 'ID2', ...)`. A `JOIN` against the corpus is slow, and returns articles
more than once for the publications with repeated rows.

The location is where the publication is based, not what an article is about. For places mentioned in
an article, use the `GPE` and `LOC` [entities](#entities).

## Example queries

Run these after scoping `tdm_data` to a date window (see [Getting started](getting-started.md)).

Articles per day:

```sql
SELECT article_date, count(*) AS articles
FROM tdm_data GROUP BY 1 ORDER BY 1
```

Most-mentioned people:

```sql
SELECT e.text, count(*) AS mentions
FROM tdm_data, UNNEST(entities) AS u(e)
WHERE e.label = 'PERSON'
GROUP BY 1 ORDER BY 2 DESC LIMIT 10
```

Most common tokens:

```sql
SELECT token, count(*) AS n
FROM (SELECT UNNEST(tokenized) AS token FROM tdm_data)
GROUP BY 1 ORDER BY 2 DESC LIMIT 10
```

Articles containing a word (tokens are lowercase and may carry punctuation, so also try the
variants `'coronavirus,'` and `'coronavirus.'`):

```sql
SELECT count(*) FROM tdm_data WHERE list_contains(tokenized, 'coronavirus')
```

Publishers based in one state:

```sql
SELECT publisher_id, paper_name, city, county
FROM tdm_locations WHERE state = 'FL' ORDER BY paper_name
```

Articles from the publishers you picked (put their IDs in the list):

```sql
SELECT article_date, publisher_id, paper_name, snippet
FROM tdm_data
WHERE publisher_id IN ('ID1', 'ID2')
LIMIT 100
```

Articles on a topic from those publishers:

```sql
SELECT publisher_id, any_value(paper_name) AS paper_name, count(*) AS hits
FROM tdm_data
WHERE publisher_id IN ('ID1', 'ID2') AND list_contains(tokenized, 'coronavirus')
GROUP BY 1 ORDER BY hits DESC
```
