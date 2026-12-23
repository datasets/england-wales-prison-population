"""Small helpers for gov.uk: polite downloads and the Content API (no key needed)."""
import json, time, urllib.error, urllib.request

UA = "datahub-commons-refresh/1.0 (+https://github.com/datasets)"
API = "https://www.gov.uk/api/content/government/"


def get(url, missing_ok=False, tries=5):
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - wait and retry, then fail loudly
            code = getattr(e, "code", None)
            if code == 404 and missing_ok:
                return None
            if attempt == tries or code in (401, 403, 404):
                raise SystemExit(f"fetch: {url}: {e}")
            time.sleep(10 * attempt)


def attachments(page):
    """The files listed on a gov.uk page, or None if there is no such page yet."""
    body = get(API + page, missing_ok=True)
    return None if body is None else [a for a in json.loads(body)["details"].get("attachments", []) if a.get("attachment_type") == "file"]
