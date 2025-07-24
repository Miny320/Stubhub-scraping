# StubHub Event Ticket Scraper

This project scrapes ticket listings for events from StubHub using Playwright and httpx. It supports concurrent scraping of multiple event URLs and saves filtered ticket data to NDJSON files.

## Features

- Scrapes ticket listings for one or more StubHub event URLs
- Uses Playwright for browser automation and httpx for API requests
- Saves filtered ticket data to `filtered_stubhub_items_<eventid>.ndjson`
- Supports input URLs via command line, `urls.txt`, or `urls.csv`
- Configurable concurrency

## Requirements

- Python 3.8+
- See `requirements.txt` for Python dependencies
- Playwright browsers (see below)

## Installation

1. **Clone the repository:**

   ```bash
   git clone <your-repo-url>
   cd stubhub-scraping
   ```

2. **Install Python dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Install Playwright browsers:**
   ```bash
   playwright install
   ```

## Usage

### 1. Provide URLs

- **Command line:**
  ```bash
  python main.py https://www.stubhub.com/event/123456789 https://www.stubhub.com/event/987654321
  ```
- **urls.txt:**
  - Place one event URL per line in a file named `urls.txt`.
- **urls.csv:**
  - Place event URLs in the first column of a file named `urls.csv` (header optional).

### 2. Run the Scraper

```bash
python main.py
```

### 3. Output

- For each event, a file named `filtered_stubhub_items_<eventid>.ndjson` will be created with filtered ticket data.

## Notes

- The script launches a visible browser window by default. To run headless, change `headless=False` to `headless=True` in `scraper.py`.
- Concurrency can be adjusted by changing the `CONCURRENCY` variable in `main.py`.

## License

MIT
