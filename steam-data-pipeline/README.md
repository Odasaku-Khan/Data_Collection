# Steam Data Pipeline

## Project overview

This project collects game data from the Steam store, cleans it, and stores it in a local SQLite database. The three steps are automated as one Apache Airflow DAG (`steam_data_pipeline`), so the whole process can be run, retried, and monitored from the Airflow dashboard instead of running scripts by hand.

For each game, the pipeline keeps: `app_id`, `title`, `price`, and `release_date`.

## Technologies

- Python 3.14
- Playwright (Chromium) for browser-based scraping
- Apache Airflow 3.4.0 (with `apache-airflow-providers-standard` for `BashOperator`)
- Pendulum for timezone-aware dates in the DAG
- SQLite (`sqlite3`, `json`, `pathlib`, `asyncio` come with Python)

## Project structure

```text
steam-data-pipeline/
├── dags/
│   └── pipeline.py       # Airflow DAG definition
├── src/
│   ├── scraper.py        # downloads raw data -> data/games_data.json
│   ├── cleaner.py        # cleans data -> data/cleaned_games_data.json
│   └── loader.py         # loads data -> data/steam_games.db
├── data/                 # JSON files and the SQLite database
├── requirements.txt
└── README.md
```

- `dags/` – the Airflow pipeline that connects the three scripts.
- `src/` – the Python scripts that do the actual work.
- `data/` – input and output files created by the scripts.

## Pipeline workflow

```text
download_data >> clean_data >> upload_data
```

| Task | Script | What it does |
| --- | --- | --- |
| `download_data` | `src/scraper.py` | Opens `store.steampowered.com/search` in Chromium, keeps scrolling until the page has loaded at least 701 result rows (the target set in the `while` condition), and reads title, price, release date, and app ID of each row. Saves `games_data.json`. Loaded rows are not all valid records because some are dropped later in cleaning. |
| `clean_data` | `src/cleaner.py` | Loads `games_data.json`, removes bad records, and saves `cleaned_games_data.json`. |
| `upload_data` | `src/loader.py` | Creates the `games` table if needed and inserts the cleaned records into `steam_games.db`. |

DAG settings: `@daily` schedule, `catchup=False`, start date `2026-12-01` (`Asia/Almaty`), `retries=2`, `retry_delay=1 minute`.

## Data cleaning

- Games without a price are skipped (a warning with their count is printed).
- Games without an `app_id` are skipped.
- Duplicate `app_id` values are skipped; only the first one is kept.
- Price and release date are converted to the types stored in the database (`price` as `REAL`, `release_date` as `TEXT`).

## Database

Table `games`:

| Column | Type |
| --- | --- |
| `app_id` | `TEXT`, `PRIMARY KEY`, `NOT NULL` |
| `title` | `TEXT`, `NOT NULL` |
| `price` | `REAL` |
| `release_date` | `TEXT` |

The loader uses an UPSERT (`INSERT ... ON CONFLICT(app_id) DO UPDATE`). If a game already exists, its title, price, and release date are updated instead of creating a duplicate row.

Confirm the schema of the existing database before relying on column types:

```bash
sqlite3 data/steam_games.db "PRAGMA table_info(games);"
```

Verify that `app_id` is reported as `TEXT` with `pk=1` and `notnull=1` (if an older database file was created with `INTEGER PRIMARY KEY`, update or recreate the database file so it matches the schema above).

## Installation

Run all commands from the project directory (`steam-data-pipeline`, the folder that contains `dags/`, `src/`, and `requirements.txt`). Commands for macOS / Linux:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
```

`requirements.txt` was created with `pip freeze`, so it lists Airflow and all of its dependencies with exact versions. Installing it in a new, empty virtual environment is the way to check that it works on another computer.

## Running Airflow

Airflow must be started with the project's DAG folder configured; otherwise it will not find `pipeline.py`. Run this from the project directory, in the same terminal where the virtual environment is active:

```bash
export AIRFLOW__CORE__DAGS_FOLDER="$(pwd)/dags"
airflow standalone
```

The dashboard is available at `http://localhost:8080`. Find the `steam_data_pipeline` DAG and trigger it manually.

To test the whole DAG once from the terminal without the scheduler:

```bash
airflow dags test steam_data_pipeline -B dags-folder
```

## Results

- The DAG `steam_data_pipeline` finished with state `success` in several manual runs (full run duration about 45 s in the last test).
- Raw records: `750`
- Cleaned records: `741`
- Records in SQLite after the last run: `741`

Cleaning removed 9 of the 750 scraped records (a 1.2% reduction). Possible causes include missing fields and duplicate `app_id` values; the latest counts alone do not establish how many records each category accounts for.

During testing, the scraper once timed out. Airflow waited for the retry delay and ran the task again, and the second attempt succeeded, which shows the retry configuration works.

## Limitations

- Network timeouts or slow page loading can make the scraper fail; Airflow retries the task up to 2 times (one initial execution plus up to two retries, i.e., a maximum of three attempts).
- The scraper depends on Steam's page structure (CSS classes such as `.search_result_row`). If Steam changes its HTML, the selectors must be updated.
- Steam may restrict access or change what it shows depending on region or too many requests.
- The scraper scrolls until it reaches its row target and has no maximum number of attempts, so if Steam stops loading new rows the task would keep running until it is stopped.
- The scraper opens a visible browser window (`headless=False`), so it needs a machine with a display.
- Old records are never removed from SQLite, so games removed from Steam stay in the database.