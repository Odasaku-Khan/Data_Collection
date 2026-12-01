from datetime import datetime, timedelta
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from pathlib import Path
import pendulum
import sys


PROJECT_DIR = Path(__file__).resolve().parents[1]
python_path = sys.executable


with DAG(
    "steam_data_pipeline",
    default_args={
        "depends_on_past": False,
        "retry_delay": timedelta(minutes=1),
        "retries": 2,
        "owner": "airflow"
        },
    description="A data pipeline for processing Steam game data",
    schedule="@daily",
    catchup=False,
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Almaty"),
) as dag:
    t1 = BashOperator(
        task_id="download_data",
        bash_command=f"{python_path} {PROJECT_DIR / 'src' / 'scraper.py'}",
    )
    t2 = BashOperator(
        task_id="clean_data",
        bash_command=f"{python_path} {PROJECT_DIR / 'src' / 'cleaner.py'}",
    )
    t3 = BashOperator(
        task_id="upload_data",
        bash_command=f"{python_path} {PROJECT_DIR / 'src' / 'loader.py'}",
    )
    t1 >> t2 >> t3