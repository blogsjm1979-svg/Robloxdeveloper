"""A small, polite HTTP client for Roblox's documented web APIs.

Only the Python standard library is used, so the scripts run on any machine
with Python 3.9+ and an internet connection (Linux included).

Rules this client follows (from Roblox's Creator Terms, "Roblox API" section):
- call only endpoints documented at create.roblox.com/docs/cloud
- identify the client honestly with a fixed User-Agent
- slow down on HTTP 429 and honour Retry-After
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "roblox-niche-research/1.0 (open-source research script; python-urllib)"


class Client:
    def __init__(self, min_gap_seconds: dict[str, float] | None = None, log=None):
        # Minimum seconds between two requests to the same host.
        self.min_gap = {"default": 1.0, "catalog.roblox.com": 2.0}
        if min_gap_seconds:
            self.min_gap.update(min_gap_seconds)
        self.last_call: dict[str, float] = {}
        self.api_key = os.environ.get("ROBLOX_API_KEY") or None
        self.log = log or (lambda msg: print(msg, flush=True))
        self.calls: list[dict] = []  # request log, saved with each snapshot

    def _wait(self, host: str) -> None:
        gap = self.min_gap.get(host, self.min_gap["default"])
        elapsed = time.monotonic() - self.last_call.get(host, 0.0)
        if elapsed < gap:
            time.sleep(gap - elapsed)
        self.last_call[host] = time.monotonic()

    def request(self, method: str, url: str, params=None, body=None, use_key=False, retries=5):
        """Return (status, parsed_json_or_None). Never raises on HTTP errors."""
        if params:
            url = url + "?" + urllib.parse.urlencode(params, doseq=True)
        host = urllib.parse.urlparse(url).netloc
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if use_key and self.api_key:
            headers["x-api-key"] = self.api_key
        delay = 2.0
        status, payload = 0, None
        for attempt in range(retries):
            self._wait(host)
            req = urllib.request.Request(url, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    status = resp.status
                    raw = resp.read()
                    payload = json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                status = e.code
                raw = e.read()
                try:
                    payload = json.loads(raw) if raw else None
                except ValueError:
                    payload = {"_raw": raw[:500].decode("utf-8", "replace")}
                if status == 429 or status >= 500:
                    wait = float(e.headers.get("Retry-After") or delay)
                    self.log(f"  {status} from {host}; waiting {wait:.0f}s (attempt {attempt + 1})")
                    time.sleep(wait)
                    delay = min(delay * 2, 60)
                    continue
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                status, payload = -1, {"_error": str(e)}
                time.sleep(delay)
                delay = min(delay * 2, 60)
                continue
            break
        self.calls.append({"t": time.time(), "method": method, "url": url, "status": status})
        return status, payload

    def get(self, url, params=None, use_key=False):
        return self.request("GET", url, params=params, use_key=use_key)

    def post(self, url, body, use_key=False):
        return self.request("POST", url, body=body, use_key=use_key)
