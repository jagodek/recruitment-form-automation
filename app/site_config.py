from pathlib import Path
from urllib.parse import urlparse
import yaml


def validate_workday_url(url: str) -> None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https":
        raise ValueError("Only HTTPS URLs are allowed.")
    if not (host == "myworkdayjobs.com" or host.endswith(".myworkdayjobs.com")):
        raise ValueError(
            "This starter only accepts hosts under myworkdayjobs.com. "
            "Check that you supplied the employer's Workday career URL."
        )


def load_site_config(path: str) -> dict:
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(config, dict) or "site" not in config:
        raise ValueError("Invalid site configuration.")
    return config
