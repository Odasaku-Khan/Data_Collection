### Complete Project Data Dictionary — Steam Data Pipeline

#### 1. Configuration & Orchestration Parameters (`dags/pipeline.py`)

| Parameter / Variable | Type | Value / Structure | Scope | Description |
| --- | --- | --- | --- | --- |
| `PROJECT_DIR` | `pathlib.Path` | `Path(__file__).resolve().parents[1]` | Global | Root directory path of `steam-data-pipeline` used to locate `src/` scripts reliably regardless of Airflow's working directory. |
| `python_path` | `str` | `sys.executable` | Global | Absolute path to the active `.venv` Python 3.14 interpreter so `BashOperator` executes scripts with Playwright and dependencies available. |
| `dag_id` | `str` | `"steam_data_pipeline"` | DAG | Unique identifier for the workflow in Apache Airflow. |
| `schedule` | `str` | `"@daily"` | DAG | Cron/preset execution interval triggering one run per day. |
| `start_date` | `pendulum.DateTime` | `2026-12-01` (`Asia/Almaty`) | DAG | Timezone-aware activation timestamp for scheduling. |
| `catchup` | `bool` | `False` | DAG | Disables backfilling historical runs prior to the current date. |
| `retries` | `int` | `2` | `default_args` | Maximum number of automatic retry attempts per task upon failure (up to 3 total attempts). |
| `retry_delay` | `datetime.timedelta` | `timedelta(minutes=1)` | `default_args` | Wait duration before Airflow retries a failed task instance. |
| `t1` (`download_data`) | `BashOperator` | Runs `src/scraper.py` | Task 1 | Scrapes raw Steam store search rows into `data/games_data.json`. |
| `t2` (`clean_data`) | `BashOperator` | Runs `src/cleaner.py` | Task 2 | Filters invalid/duplicate records into `data/cleaned_games_data.json`. |
| `t3` (`upload_data`) | `BashOperator` | Runs `src/loader.py` | Task 3 | Upserts cleaned records into `data/steam_games.db` (`t1 >> t2 >> t3`).

 |

---

#### 2. Raw Extraction Stage (`src/scraper.py` → `data/games_data.json`)

**Artifact Format:** JSON Array of Objects (`list[dict]`) — `750` records in latest run.

| Key Name | Python / JSON Type | HTML Source / Locator | Nullable | Extraction Logic & Description |
| --- | --- | --- | --- | --- |
| `title` | `str` | `.search_name .title` (`inner_text()`) | No | Display title of the game or bundle listed in Steam search results. |
| `price` | `str | None` | `.discount_final_price` (`inner_text()`) | Yes | Raw price string extracted when `.discount_final_price` count `> 0` (e.g., `"$19.99"`, `"Free"`), otherwise set to `None`. |
| `release_date` | `str` | `.search_released` (`inner_text()`) | No (may be empty string) | Unparsed release date text displayed on the search result row (e.g., `"14 Nov, 2026"`). |
| `app_id` | `str | None` | `data-ds-appid` (`get_attribute()`) | Yes | Steam application ID attribute attached to `.search_result_row`; `None` if the row is a bundle or non-standard listing without `data-ds-appid`. |

**Scraper Runtime Variables:**

* `current` (`int`): Count of `.search_result_row` elements loaded in the DOM; loop runs `while current < 701`, scrolling `window.scrollTo(0, document.documentElement.scrollHeight)` with a `1000` ms timeout per step.



---

#### 3. Cleaning & Transformation Stage (`src/cleaner.py` → `data/cleaned_games_data.json`)

**Artifact Format:** JSON Array of Objects (`list[dict]`) — `741` records in latest run (`9` removed, `1.2%` reduction).

| Field Name | Output Type | Validation / Transformation Rule | Nullable | Description |
| --- | --- | --- | --- | --- |
| `app_id` | `str` | Dropped if `game["app_id"] is None` or already present in `unique_app_ids` (`set`) | No | Deduplicated primary key identifier; only the first occurrence of each `app_id` is retained. |
| `title` | `str` | Preserved from raw record after passing `app_id` and `price` checks | No | Cleaned game title string. |
| `price` | `float` (`REAL`) | Dropped if `game["price"] is None`; parsed/standardized to numeric float | No | Numeric price ready for SQLite `REAL` storage. |
| `release_date` | `str` (`TEXT`) | Standardized as string (`TEXT`) | Yes | Formatted release date string preserved for database ingestion.

 |

---

#### 4. Persistent Storage Stage (`src/loader.py` → `data/steam_games.db`)

**Table Name:** `games` (idempotent load via `INSERT INTO games ... ON CONFLICT(app_id) DO UPDATE SET ...`).

| Column Name | Declared SQLite Type | Constraints | Nullable | Description |
| --- | --- | --- | --- | --- |
| `app_id` | `TEXT` | `PRIMARY KEY`, `NOT NULL` | No | Unique Steam application ID; conflict target for `ON CONFLICT(app_id) DO UPDATE`. |
| `title` | `TEXT` | `NOT NULL` | No | Game title; overwritten on conflict via `excluded.title`. |
| `price` | `REAL` | — | Yes | Floating-point game price; overwritten on conflict via `excluded.price`. |
| `release_date` | `TEXT` | — | Yes | Release date text; overwritten on conflict via `excluded.release_date`.

 |

*(Note: In the existing local `steam_games.db` file initialized before the DDL update, `PRAGMA table_info(games)` reports `INTEGER` affinity on `app_id` because SQLite preserves existing table definitions until the database file is recreated.)*

---

#### 5. Environment & Dependency Artifacts

| File | Format | Role in Pipeline |
| --- | --- | --- |
| `requirements.txt` | Plain Text (`pip freeze`) | Pins exact package versions (`apache-airflow==3.4.0`, `apache-airflow-providers-standard==1.21.0`, `playwright`, `pendulum`, etc.) for reproducible environment setup.

 |
| `README.md` | Markdown | Documents installation, `AIRFLOW__CORE__DAGS_FOLDER` configuration, DAG workflow, schema verification, test metrics, and operational limitations. |