import os 
import json
from pathlib import Path
from datetime import datetime


PROJECT_DIR = Path(__file__).resolve().parents[1]
data_dir = PROJECT_DIR / "data"

def load_games_data():
    data_file = data_dir / "games_data.json"
    if not data_file.exists():
        raise FileNotFoundError(f"{data_file} does not exist. Please run the scraper first.")

    with open(data_file, "r") as f:
        games_data = json.load(f)

    if price_none := [game for game in games_data if game["price"] is None]:
        print(f"Warning: {len(price_none)} games have no price information.")

    print(f"Loaded {len(games_data)} games from {data_file}.")

    if no_app_ids := [game["app_id"] for game in games_data if game["app_id"] is None]:
        print(f"Warning: {len(no_app_ids)} games have no app_id information.")

    print(f"Unique app_ids: {len(set(game['app_id'] for game in games_data if game['app_id'] is not None))}")

    return games_data

def clean_games_data(games_data):
    cleaned_data = []
    unique_app_ids = set()
    for game in games_data:
        game = game.copy()  
        if game["price"] is None or game["app_id"] is None:
            continue  

        if game["app_id"] in unique_app_ids:
            print(f"Warning: Duplicate app_id '{game['app_id']}' found for game '{game['title']}'. Skipping.")
            continue

        for date_field in ["release_date"]:
            if game[date_field]:
                try:
                    game[date_field] = datetime.strptime(game[date_field], "%d %b, %Y").strftime("%Y-%m-%d")
                except ValueError:
                    print(f"Warning: Could not parse date '{game[date_field]}' for game '{game['title']}'. Setting to None.")
                    game[date_field] = None

        price_str = game["price"].replace("₸", "").replace(" ", "").replace(",", ".").strip()
        if game["price"] == "Free":
            game["price"] = 0.0

        try:
            if game["price"] != 0.0:
                game["price"] = float(price_str)
        except ValueError:
            print(f"Warning: Could not convert price '{game['price']}' for game '{game['title']}'. Skipping.")
            continue

        unique_app_ids.add(game["app_id"])
        cleaned_data.append(game)

    print(f"Cleaned data contains {len(cleaned_data)} games after removing entries with missing or invalid data.")
    print(f"Unique app_ids in cleaned data: {len(unique_app_ids)}")

    return cleaned_data


if __name__ == "__main__":
    games_data = load_games_data()
    cleaned_games_data = clean_games_data(games_data)

    with open(data_dir / "cleaned_games_data.json", "w") as f:
        json.dump(cleaned_games_data, f, indent=2, ensure_ascii=False)
