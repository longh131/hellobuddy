"""Parent-controlled website whitelist."""

from __future__ import annotations

from urllib.parse import urlparse

from app.config import save_config


def normalize_domain(value: str) -> str:
    """Turn a URL or host into a lowercase domain."""
    raw = (value or "").strip().lower()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "https://" + raw
    host = urlparse(raw).hostname or ""
    return host[4:] if host.startswith("www.") else host


def allowed(url: str, whitelist: list[str]) -> bool:
    """True when the URL host is on the parent whitelist."""
    host = normalize_domain(url)
    if not host:
        return False
    allowed_hosts = {normalize_domain(item) for item in whitelist if item}
    return any(host == item or host.endswith("." + item) for item in allowed_hosts if item)


def add_domain(cfg: dict, value: str) -> str:
    """Add one domain to the whitelist and save config."""
    domain = normalize_domain(value)
    if not domain:
        return "没有看懂网站地址。"
    current = [normalize_domain(item) for item in (cfg.get("whitelist") or [])]
    if domain not in current:
        current.append(domain)
    cfg["whitelist"] = current
    save_config(cfg)
    return f"已把 {domain} 加入白名单。"
