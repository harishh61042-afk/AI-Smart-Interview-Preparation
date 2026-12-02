"""Small provider adapter for live job search. Results are never fabricated or cached."""
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json


class JobProviderError(Exception):
    pass


def _utc_datetime(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def _apply_url(value):
    """Accept only HTTPS Adzuna URLs from the configured listing provider."""
    from urllib.parse import urlsplit
    try:
        parts = urlsplit(str(value or ""))
        allowed = ("adzuna.in", "adzuna.co.in", "adzuna.co.uk", "adzuna.com", "adzuna.com.au", "adzuna.ca",
                   "adzuna.de", "adzuna.fr", "adzuna.nl", "adzuna.be", "adzuna.at", "adzuna.ch", "adzuna.it",
                   "adzuna.es", "adzuna.pl", "adzuna.co.za", "adzuna.com.br", "adzuna.co.nz", "adzuna.sg", "adzuna.com.mx")
        if parts.scheme == "https" and parts.hostname and any(
                parts.hostname == host or parts.hostname.endswith("." + host) for host in allowed):
            return value
    except ValueError:
        pass
    return None


def validate_adzuna_url(value):
    return _apply_url(value)


def validate_adzuna_url(value):
    return _apply_url(value)


def validate_adzuna_url(value):
    return _apply_url(value)


class AdzunaProvider:
    """Adzuna search adapter. Requires owner-configured app_id and app_key."""
    source = "Adzuna"

    def __init__(self, app_id, app_key, country="in", timeout=6):
        self.app_id = (app_id or "").strip()
        self.app_key = (app_key or "").strip()
        self.country = (country or "in").lower()
        self.timeout = min(max(int(timeout), 2), 10)

    @property
    def configured(self):
        return bool(self.app_id and self.app_key)

    def search(self, query, location="", page=1, full_time=False):
        if not self.configured:
            raise JobProviderError("Live job search is not configured. Add Adzuna app credentials to backend/.env.")
        if self.country not in {"in", "gb", "us", "au", "ca", "de", "fr", "nl", "be", "at", "ch", "it", "es", "pl", "za", "br", "mx", "sg", "nz"}:
            raise JobProviderError("The configured Adzuna country is not supported by this application.")
        page = min(max(int(page), 1), 10)
        params = {"app_id": self.app_id, "app_key": self.app_key, "what": query[:100], "where": location[:100],
                  "results_per_page": 20, "content-type": "application/json"}
        if full_time:
            params["full_time"] = 1
        url = f"https://api.adzuna.com/v1/api/jobs/{self.country}/search/{page}?{urlencode(params)}"
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "SmartPrep/2.0 academic-career-preparation"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read(1_500_000).decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 429:
                raise JobProviderError("Adzuna rate limit reached. Wait before searching again.") from None
            if exc.code in (401, 403):
                raise JobProviderError("Adzuna rejected the configured credentials or application permissions.") from None
            raise JobProviderError(f"Adzuna returned HTTP {exc.code}.") from None
        except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
            raise JobProviderError("Adzuna could not be reached or returned an invalid response. Try again later.") from None

        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise JobProviderError("Adzuna returned an unexpected response.")
        jobs = []
        for item in payload["results"][:20]:
            if not isinstance(item, dict) or not item.get("id") or not item.get("title"):
                continue
            company = item.get("company") or {}
            place = item.get("location") or {}
            salary_min, salary_max = item.get("salary_min"), item.get("salary_max")
            predicted = bool(item.get("salary_is_predicted"))
            jobs.append({
                "id": str(item["id"])[:100], "title": str(item["title"])[:255],
                "company": str(company.get("display_name") or "")[:255],
                "location": str(place.get("display_name") or "")[:255],
                "description": str(item.get("description") or "")[:2400],
                "apply_url": _apply_url(item.get("redirect_url")),
                "published_at": _utc_datetime(item.get("created")),
                "contract_type": str(item.get("contract_type") or "")[:80],
                "contract_time": str(item.get("contract_time") or "")[:80],
                "salary_min": salary_min if isinstance(salary_min, (int, float)) else None,
                "salary_max": salary_max if isinstance(salary_max, (int, float)) else None,
                "salary_predicted": predicted,
            })
        return {"jobs": jobs, "total": payload.get("count", len(jobs)), "page": page, "source": self.source}
