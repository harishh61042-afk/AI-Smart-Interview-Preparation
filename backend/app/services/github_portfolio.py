"""Bounded analysis of public GitHub profile and repository metadata."""
import base64
import json
import re
from collections import Counter
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


USERNAME_RE = re.compile(r"^(?!-)[A-Za-z0-9-]{1,39}(?<!-)$")
MAX_RESPONSE = 600_000


class GitHubPortfolioError(Exception):
    pass


def validate_username(username):
    value = (username or "").strip()
    if not USERNAME_RE.fullmatch(value) or "--" in value:
        raise GitHubPortfolioError("Enter a GitHub username using letters, numbers or single hyphens.")
    return value


def _get_json(path, timeout=5):
    request = Request("https://api.github.com/" + path.lstrip("/"), headers={
        "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "SmartPrep-Career-Preparation/2.0",
    })
    try:
        with urlopen(request, timeout=min(max(timeout, 2), 8)) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise GitHubPortfolioError("GitHub returned a response that exceeded the analysis limit.")
        return json.loads(raw.decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            raise GitHubPortfolioError("That public GitHub profile or repository was not found.") from None
        if exc.code in (403, 429):
            raise GitHubPortfolioError("GitHub rate limit reached. Wait before retrying the portfolio analysis.") from None
        raise GitHubPortfolioError(f"GitHub returned HTTP {exc.code}.") from None
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise GitHubPortfolioError("GitHub could not be reached or returned invalid public data.") from None


def _readme_check(username, repo_name):
    owner = quote(username, safe="")
    repo = quote(repo_name, safe="")
    data = _get_json(f"repos/{owner}/{repo}/readme")
    content = data.get("content") if isinstance(data, dict) else None
    if not content:
        return {"present": False, "sections": []}
    try:
        text = base64.b64decode(content, validate=False).decode("utf-8", errors="replace")[:16000]
    except (ValueError, TypeError):
        return {"present": True, "sections": [], "unreadable": True}
    headers = [line.lstrip("# ").strip().casefold() for line in text.splitlines() if line.startswith("#")]
    categories = {
        "overview": ("overview", "about", "introduction"),
        "setup": ("installation", "setup", "getting started"),
        "usage": ("usage", "how to use", "examples"),
        "tests": ("test", "testing"),
        "license": ("license",),
    }
    sections = [label for label, aliases in categories.items() if any(any(a in h for a in aliases) for h in headers)]
    return {"present": True, "sections": sections}


def analyze_public_portfolio(username):
    username = validate_username(username)
    owner = quote(username, safe="")
    profile = _get_json(f"users/{owner}")
    if not isinstance(profile, dict) or profile.get("type") != "User":
        raise GitHubPortfolioError("Enter an individual public GitHub username.")
    repositories = _get_json(f"users/{owner}/repos?type=owner&sort=updated&per_page=20")
    if not isinstance(repositories, list):
        raise GitHubPortfolioError("GitHub returned an unexpected repository list.")
    repos = []
    for repo in repositories[:20]:
        if not isinstance(repo, dict) or repo.get("fork"):
            continue
        name = str(repo.get("name") or "")[:100]
        if not name:
            continue
        repos.append({
            "name": name, "description": str(repo.get("description") or "")[:280],
            "language": str(repo.get("language") or "")[:60], "updated_at": str(repo.get("updated_at") or "")[:32],
            "license": str((repo.get("license") or {}).get("spdx_id") or "Not listed")[:60],
            "url": f"https://github.com/{owner}/{quote(name, safe='')}",
        })

    language_counts = Counter(repo["language"] for repo in repos if repo["language"])
    # Limit README requests to the two most recently updated non-fork repositories.
    readmes = {}
    for repo in repos[:2]:
        try:
            readmes[repo["name"]] = _readme_check(username, repo["name"])
        except GitHubPortfolioError as exc:
            if "not found" not in str(exc):
                raise
            readmes[repo["name"]] = {"present": False, "sections": []}

    return {
        "username": username, "profile_url": f"https://github.com/{owner}",
        "public_repositories": profile.get("public_repos", len(repos)),
        "repository_sample": len(repos), "retrieved_repositories": repos,
        "languages": language_counts.most_common(8), "readmes": readmes,
        "retrieved_at": datetime.now(timezone.utc),
        "notice": "This analysis uses public profile data only. It does not verify authorship, skill level or ownership contribution.",
    }
