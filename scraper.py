import asyncio
import json
from pathlib import Path
from playwright.async_api import Playwright, TimeoutError as PlaywrightTimeoutError
import httpx
from utils import cookies_to_header, get_event_id
import re


async def extract_page_visit_id(page):
    """Try multiple methods to extract the PageVisitId from the page."""
    try:
        content = await page.content()
        match = re.search(r'PageVisitId\s*:\s*"([A-Z0-9\-]+)"', content)
        if match:
            return match.group(1)
    except Exception:
        pass

    try:
        page_visit_id = await page.evaluate("window.PageVisitId || null")
        if page_visit_id:
            return page_visit_id
    except Exception:
        pass

    try:
        page_visit_id = await page.evaluate("window.localStorage.getItem('PageVisitId')")
        if page_visit_id:
            return page_visit_id
    except Exception:
        pass

    try:
        cookies = await page.context.cookies()
        for c in cookies:
            if c['name'] == 'PageVisitId':
                return c['value']
    except Exception:
        pass

    return None


async def fetch_ticket_page(url, cookies, page_visit_id, current_page, user_agent):
    """Fetch a single ticket page using httpx."""
    headers = {
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Content-Type": "application/json",
        "Origin": "https://www.stubhub.com",
        "Referer": url + "?quantity=24",
        "User-Agent": user_agent,
        "Cookie": cookies_to_header(cookies),
        "Sec-Ch-Ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "Priority": "u=1, i",
    }

    payload = {
        "ShowAllTickets": True,
        "HideDuplicateTicketsV2": False,
        "Quantity": 24,
        "IsInitialQuantityChange": False,
        "BetterValueTickets": True,
        "ConciergeTickets": False,
        "CurrentPage": current_page,
        "EstimatedFees": True,
        "ExcludeSoldListings": False,
        "Favorites": False,
        "HasFlexiblePricing": False,
        "HideDuplicateTicketsV2": False,
        "InstantDelivery": False,
        "IsInitialQuantityChange": False,
        "ListingNotes": "",
        "Method": "IndexSh",
        "NewListingsOnly": False,
        "PageSize": 20,
        "PageVisitId": page_visit_id or "",
        "PriceDropListingsOnly": False,
        "PriceOption": "",
        "PriceRange": "0,100",
        "Quantity": 24,
        "RemoveObstructedView": False,
        "Rows": "",
        "SeatTypes": "",
        "Seats": "",
        "Sections": "",
        "ShowAllTickets": True,
        "SortBy": "CUSTOM_RANKING",
        "SortDirection": 1,
        "TicketClasses": "",
    }

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        return resp.json()


async def scrape_event(playwright: Playwright, url: str):
    """Scrape all ticket listings for a given event URL."""
    event_id = get_event_id(url)
    if not event_id:
        print(f"Invalid event URL: {url}")
        return

    output_file = Path(f"filtered_stubhub_items_{event_id}.ndjson")
    page_size = 20
    current_page = 1
    total_pages = None
    total_fetched = 0

    browser = await playwright.chromium.launch(headless=False)  # Change to True to run headless
    page = await browser.new_page()

    try:
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            try:
                await page.wait_for_load_state('networkidle', timeout=30000)
            except PlaywrightTimeoutError:
                print(f"Network idle timeout on {url}, continuing anyway.")
        except PlaywrightTimeoutError:
            print(f"Page load timeout for {url}, continuing anyway.")

        await asyncio.sleep(5)  # Wait for scripts and cookies to settle

        cookies = await page.context.cookies()
        user_agent = await page.evaluate("() => navigator.userAgent")
        page_visit_id = await extract_page_visit_id(page)

        if not page_visit_id:
            print(f"Warning: PageVisitId token not found on {url}. Proceeding without it.")
            page_visit_id = ""

    finally:
        await page.close()
        await browser.close()

    print(f"Scraping event {event_id} with PageVisitId: {page_visit_id}")

    while True:
        try:
            data = await fetch_ticket_page(url, cookies, page_visit_id, current_page, user_agent)
        except Exception as e:
            print(f"Error fetching page {current_page} for event {event_id}: {e}")
            break

        if total_pages is None:
            total_filtered = data.get("totalFilteredListings", 0)
            total_pages = (total_filtered + page_size - 1) // page_size
            print(f"Total listings: {total_filtered}, total pages: {total_pages}")

        items = data.get("items", [])
        if not items:
            print(f"No items on page {current_page}, stopping.")
            break

        filtered_items = [{
            "id": item.get("id"),
            "eventId": item.get("eventId"),
            "section": item.get("section"),
            "sectionMapName": item.get("sectionMapName"),
            "row": item.get("row"),
            "seat": item.get("seat"),
            "seatFrom": item.get("seatFrom", ""),
            "seatTo": item.get("seatTo", ""),
            "seatFromInternal": item.get("seatFromInternal", ""),
            "availableTickets": item.get("availableTickets"),
        } for item in items]

        with output_file.open("a", encoding="utf-8") as f:
            for fi in filtered_items:
                f.write(json.dumps(fi) + "\n")

        print(f"Wrote {len(filtered_items)} items to {output_file} page {current_page}")

        total_fetched += len(filtered_items)
        current_page += 1

        if current_page > total_pages:
            print(f"Reached last page ({total_pages}) for event {event_id}.")
            break

        await asyncio.sleep(3.5)

    print(f"Finished scraping event {event_id}. Total items saved: {total_fetched}") 