"""Loopback-only checks for the local web service."""
from __future__ import annotations

ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}


def validate_bind_host(host: str) -> str:
    """Return a safe bind host or raise for public interfaces.

    The SECURITY.md "loopback only" disposition rests on this check; relaxing it
    requires a corresponding review of that document. See
    skills/miro-to-lucid/references/security-invariants.md.
    """
    normalized = (host or "").strip().lower()
    if normalized != "localhost":
        raise ValueError("The web service may only bind to hostname 'localhost'.")
    return "localhost"


def advertised_base_url(port: int) -> str:
    return f"http://localhost:{int(port)}"


def is_allowed_host_header(host_header: str | None, port: int) -> bool:
    """Validate an HTTP Host header for the selected local port.

    Defends against DNS-rebinding attempts where another browser origin tries
    to reach this loopback service by spoofing the Host header. The SECURITY.md
    disposition relies on this being invoked on every request - if you add new
    HTTP verb handlers, keep the check in place.
    """
    if not host_header:
        return False
    value = host_header.strip()
    if value.startswith("["):
        end = value.find("]")
        if end == -1:
            return False
        host = value[: end + 1]
        parsed_port = value[end + 2 :] if value[end + 1 : end + 2] == ":" else None
    elif ":" in value:
        host, parsed_port = value.rsplit(":", 1)
    else:
        host, parsed_port = value, None
    if not host:
        return False
    normalized = host.lower()
    if normalized not in ALLOWED_HOSTS:
        return False
    if parsed_port is None:
        return int(port) in (80, 443)
    try:
        return int(parsed_port) == int(port)
    except ValueError:
        return False
