import re


def cookies_to_header(cookies):
    """Convert a list of cookie dicts to a Cookie header string."""
    return "; ".join(f"{c['name']}={c['value']}" for c in cookies)


def get_event_id(url):
    """Extract the event ID from a StubHub event URL."""
    match = re.search(r"/event/(\d+)", url)
    return match.group(1) if match else None 