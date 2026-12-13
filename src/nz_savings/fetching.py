"""Polite, compliance-first HTTP fetcher with caching, rate limits, robots.txt, and circuit breaker."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

USER_AGENT = "nz-savings-skill/0.1 (+https://github.com/WilsonZheng/nz-savings-skill)"
CACHE_TTL_SECONDS = 6 * 3600
DAILY_LIMIT_PER_SOURCE = 12

_BLOCK_MARKERS = (
    "pardon our interruption",
    "captcha",
    "cf-turnstile",
    "g-recaptcha",
    "hcaptcha",
    "verify you are human",
)


def get_home_dir() -> Path:
    """Return NZ Savings home directory (~/.nz-savings or $NZ_SAVINGS_HOME)."""
    env_home = os.environ.get("NZ_SAVINGS_HOME")
    if env_home:
        return Path(env_home).expanduser()
    return Path.home() / ".nz-savings"


class FetchError(RuntimeError):
    """Raised when a fetch is blocked, disallowed, or fails without cache."""


class PoliteFetcher:
    """HTTP fetcher enforcing HTTPS-only, path rules, robots.txt, 6h cache, 12/day cap, and circuit breaker."""

    def __init__(
        self,
        home_dir: Optional[Path] = None,
        cache_ttl: int = CACHE_TTL_SECONDS,
        daily_limit: int = DAILY_LIMIT_PER_SOURCE,
    ) -> None:
        self.home_dir = home_dir or get_home_dir()
        self.cache_dir = self.home_dir / "cache"
        self.state_path = self.home_dir / "fetcher_state.json"
        self.cache_ttl = cache_ttl
        self.daily_limit = daily_limit
        self._robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}

    def _ensure_dirs(self) -> None:
        for path in (self.home_dir, self.cache_dir):
            existed = path.exists()
            path.mkdir(parents=True, exist_ok=True, mode=0o700)
            if not existed:
                os.chmod(path, 0o700)

    def _load_state(self) -> dict:
        if not self.state_path.exists():
            return {"daily_counts": {}, "circuit_broken": {}}
        try:
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {"daily_counts": {}, "circuit_broken": {}}

    def _save_state(self, state: dict) -> None:
        self._ensure_dirs()
        self.state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    @staticmethod
    def _validate_url(url: str) -> urllib.parse.ParseResult:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme.lower() != "https":
            raise FetchError(f"Only HTTPS URLs are allowed: {url}")
        path_lower = parsed.path.lower()
        if "/goto/" in path_lower or path_lower.startswith("/search") or "/search/" in path_lower:
            raise FetchError(f"Disallowed path (/goto/ or /search): {url}")
        return parsed

    def _cache_paths(self, url: str) -> tuple[Path, Path]:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        return self.cache_dir / f"{key}.body", self.cache_dir / f"{key}.meta.json"

    def _read_cache(self, url: str, allow_stale: bool = False) -> Optional[str]:
        body_path, meta_path = self._cache_paths(url)
        if not body_path.exists() or not meta_path.exists():
            return None
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            fetched_at = float(meta.get("fetched_at", 0.0))
            if not allow_stale and (time.time() - fetched_at) > self.cache_ttl:
                return None
            return body_path.read_text(encoding="utf-8")
        except (OSError, json.JSONDecodeError, ValueError):
            return None

    def _write_cache(self, url: str, body: str) -> None:
        self._ensure_dirs()
        body_path, meta_path = self._cache_paths(url)
        body_path.write_text(body, encoding="utf-8")
        meta_path.write_text(
            json.dumps({"url": url, "fetched_at": time.time()}, indent=2),
            encoding="utf-8",
        )

    def _check_robots(self, parsed: urllib.parse.ParseResult) -> bool:
        origin = f"{parsed.scheme}://{parsed.netloc}"
        rp = self._robots_cache.get(origin)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            robots_url = f"{origin}/robots.txt"
            req = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    status = getattr(resp, "status", 200)
                    if status != 200:
                        sys.stderr.write(f"[warning] robots.txt returned HTTP {status} for {origin}; failing closed\n")
                        return False
                    lines = resp.read().decode("utf-8", errors="replace").splitlines()
                rp.parse(lines)
            except Exception as exc:
                sys.stderr.write(f"[warning] failed to fetch robots.txt for {origin} ({exc}); failing closed\n")
                return False
            self._robots_cache[origin] = rp
        return rp.can_fetch(USER_AGENT, parsed.geturl())

    @staticmethod
    def _contains_block_marker(text: str) -> bool:
        lower = text.lower()
        return any(marker in lower for marker in _BLOCK_MARKERS)

    def fetch(self, url: str, source: str) -> str:
        """Fetch URL text politely. Uses 6h cache, 12/day cap, robots.txt, and circuit breaker."""
        parsed = self._validate_url(url)

        # 1. Fresh cache
        cached = self._read_cache(url, allow_stale=False)
        if cached is not None:
            return cached

        state = self._load_state()

        # 2. Circuit breaker check
        if state.get("circuit_broken", {}).get(source):
            stale = self._read_cache(url, allow_stale=True)
            if stale is not None:
                return stale
            raise FetchError(f"Source '{source}' is circuit-broken; no cache available.")

        # 3. Daily rate limit check
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        counts = state.setdefault("daily_counts", {}).setdefault(today, {})
        current_count = int(counts.get(source, 0))
        if current_count >= self.daily_limit:
            stale = self._read_cache(url, allow_stale=True)
            if stale is not None:
                return stale
            raise FetchError(f"Daily limit ({self.daily_limit}) reached for source '{source}'.")

        # 4. robots.txt check
        if not self._check_robots(parsed):
            raise FetchError(f"Blocked by robots.txt for {url}")

        # 5. Perform HTTPS request (no retries on 403/429/CAPTCHA)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = getattr(resp, "status", 200)
                body = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                state.setdefault("circuit_broken", {})[source] = f"HTTP {exc.code}"
                self._save_state(state)
                stale = self._read_cache(url, allow_stale=True)
                if stale is not None:
                    return stale
                raise FetchError(f"Source '{source}' circuit-broken on HTTP {exc.code}") from exc
            stale = self._read_cache(url, allow_stale=True)
            if stale is not None:
                return stale
            raise FetchError(f"HTTP error {exc.code} fetching {url}") from exc
        except Exception as exc:
            stale = self._read_cache(url, allow_stale=True)
            if stale is not None:
                return stale
            raise FetchError(f"Network error fetching {url}: {exc}") from exc

        if status in (403, 429) or self._contains_block_marker(body):
            state.setdefault("circuit_broken", {})[source] = "CAPTCHA/Challenge"
            self._save_state(state)
            stale = self._read_cache(url, allow_stale=True)
            if stale is not None:
                return stale
            raise FetchError(f"Source '{source}' circuit-broken due to challenge/CAPTCHA.")

        counts[source] = current_count + 1
        self._save_state(state)
        self._write_cache(url, body)
        return body
