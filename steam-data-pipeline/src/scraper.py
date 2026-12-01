import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright
import os 

os.makedirs("steam-data-pipeline/data", exist_ok=True)
PROJECT_DIR = Path(__file__).resolve().parents[1]
data_dir = PROJECT_DIR / "data"
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        await page.goto("https://store.steampowered.com/search")
        print(await page.title())
        current = await page.locator(".search_result_row").count()
        while current < 701:
            await page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            await page.wait_for_timeout(1000)
            current = await page.locator(".search_result_row").count()
            print(f"Current: {current}")

        games = await page.locator(".search_result_row").all()
        games_data = []

        for game in games:
            title = await game.locator(".search_name .title").inner_text()
            price_locator = game.locator(".discount_final_price")
            if await price_locator.count() > 0:
                price = await price_locator.first.inner_text()
            else:
                price = None

            date = await game.locator(".search_released").inner_text()
            app_id = await game.get_attribute("data-ds-appid")

            games_data.append({
                "title": title,
                "price": price,
                "release_date": date,
                "app_id": app_id
            })

        with open(data_dir / "games_data.json", "w") as f:
            json.dump(games_data, f, indent=2, ensure_ascii=False)

        await browser.close()

asyncio.run(main())