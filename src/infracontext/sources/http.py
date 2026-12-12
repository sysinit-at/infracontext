"""Authenticated JSON requests for NetBox and Redfish inventory walks."""

from typing import TYPE_CHECKING, Any
from urllib.parse import SplitResult, urljoin, urlsplit

from infracontext.query.base import describe_http_error

if TYPE_CHECKING:
    import requests


def _origin(url: SplitResult) -> tuple[str, str, int]:
    if url.scheme not in {"http", "https"} or not url.hostname or url.username is not None:
        raise ValueError("expected HTTP(S) without embedded credentials")
    port = url.port if url.port is not None else (443 if url.scheme == "https" else 80)
    return url.scheme, url.hostname, port


def source_url(base_url: str, path: str, error: type[RuntimeError], *, allow_relative: bool = True) -> str:
    """Keep resource links on the configured origin, including its TLS scheme and port."""
    try:
        base = urlsplit(base_url)
        link = urlsplit(path)
        if allow_relative and not link.scheme and not link.netloc:
            # Preserve a deployment prefix, e.g. https://host/netbox + /api/dcim/.
            link = urlsplit(f"{base_url}/{path.lstrip('/')}")
        if _origin(link) != _origin(base):
            raise error("Refusing link outside the configured source URL (scheme, host or port changed)")
    except ValueError as exc:
        raise error("Invalid source URL or resource link. Expected HTTP(S) without embedded credentials.") from exc
    # Never hand a server-supplied authority to the HTTP client. Also collapse
    # explicit default ports and fragments when checking for pagination loops.
    return link._replace(scheme=base.scheme, netloc=base.netloc, fragment="").geturl()


def get_source_json(session: requests.Session, url: str, error: type[RuntimeError], **kwargs: Any) -> dict[str, Any]:
    """Fetch a validated URL, checking each redirect before forwarding credentials."""
    import requests

    try:
        for _ in range(requests.models.DEFAULT_REDIRECT_LIMIT + 1):
            response = session.get(url, allow_redirects=False, **kwargs)
            if response.status_code not in (301, 302, 303, 307, 308):
                break
            location = response.headers.get("Location")
            if not location:
                raise error(f"HTTP {response.status_code} redirect without Location from {url}")
            url = source_url(url, urljoin(url, location), error)
        else:
            raise error(f"Too many redirects from {url}")
    except requests.RequestException as exc:
        raise error(f"Request to {url} failed: {exc}") from exc
    except ValueError as exc:
        raise error(f"Invalid source URL or redirect from {url}") from exc
    if response.status_code >= 400:
        raise error(describe_http_error(url, response))
    try:
        data = response.json()
    except ValueError as exc:
        raise error(f"Invalid JSON from {url}") from exc
    if not isinstance(data, dict):
        raise error(f"Unexpected JSON shape from {url} (expected object)")
    return data
