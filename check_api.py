"""API Health Checker script.

Validates the availability of remote SVG badge / telemetry services with:
- Standard User-Agent header (prevents 403 Forbidden from Cloudflare/Vercel)
- Safe fallback from HEAD to GET (handles 405 Method Not Allowed)
- Proper resource management (auto-closing response context)
- Deterministic exit codes for CI/CD automation (0 for UP, 1 for DOWN)
"""

import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_URL = (
    "https://github-profile-trophy.vercel.app/"
    "?username=indrajitkumar23541-a11y&theme=tokyonight&no-frame=true&no-bg=true&margin-w=15"
)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def check_endpoint(url: str, timeout: int = 5) -> tuple[bool, str]:
    """Check if the given HTTP(S) URL is reachable and returns HTTP 200.

    Attempts a HEAD request first, falling back to a GET request if HEAD fails or is rejected.

    Returns:
        tuple (is_up: bool, message: str)
    """
    if timeout <= 0:
        return False, f"DOWN: timeout must be positive, got {timeout}"

    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False, f"DOWN: invalid HTTP(S) URL '{url}'"

    headers = {"User-Agent": USER_AGENT}

    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    suffix = " via GET fallback" if method == "GET" else " via HEAD"
                    return True, f"UP (HTTP {resp.status}{suffix})"
                return False, f"DOWN (HTTP {resp.status} via {method})"
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (400, 403, 405, 501):
                continue
            return False, f"DOWN (HTTP {e.code}: {e.reason})"
        except Exception as e:
            if method == "HEAD":
                continue
            return False, f"DOWN: {e}"

    return False, "DOWN (Unknown response)"


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python check_api.py [url]")
        print("Probes an API endpoint and checks its availability status.")
        return 0

    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    print(f"Checking API: {url}")
    is_up, message = check_endpoint(url)
    if is_up:
        print(f"API Status: {message}")
        return 0
    else:
        print(f"API Status: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
