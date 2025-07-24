import asyncio
import os
import sys
import csv
from playwright.async_api import async_playwright
from scraper import scrape_event

CONCURRENCY = 3


def load_urls():
    """Load URLs from command line arguments, urls.txt, or urls.csv."""
    if len(sys.argv) > 1:
        return sys.argv[1:]
    if os.path.exists("urls.txt"):
        with open("urls.txt") as f:
            return [line.strip() for line in f if line.strip()]
    if os.path.exists("urls.csv"):
        with open("urls.csv") as f:
            reader = csv.reader(f)
            return [row[0] for row in reader if row]
    return []


async def main(urls):
    semaphore = asyncio.Semaphore(CONCURRENCY)

    async with async_playwright() as playwright:
        async def sem_task(url):
            async with semaphore:
                await scrape_event(playwright, url)
        tasks = [sem_task(url) for url in urls]
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    urls_to_scrape = load_urls()
    if not urls_to_scrape:
        print("No URLs provided. Please pass URLs as arguments or put them in urls.txt or urls.csv")
        exit(1)
    asyncio.run(main(urls_to_scrape))
