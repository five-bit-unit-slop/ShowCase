#!/usr/bin/env python3
"""ShowCase - a small CLI that demonstrates the MITM server API.

Run without arguments for the interactive menu, or use a subcommand to run a
single step (or the full demo) from a script.  ``python main.py --help`` lists
every command.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence
from urllib.parse import urlparse

import colorama
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

__version__ = "2.2.0"

APP_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = APP_DIR / "config.json"
DEFAULT_BASE_URL = "https://mitm-server.5bus.workers.dev"
ANSI_RESET = "\x1b[0m"


# ---------------------------------------------------------------------------
# Banner
# ---------------------------------------------------------------------------
# One source of truth for the logo.  ``▐`` is the white edge, ``█`` the orange
# body; each renderer below maps those two glyphs to the best colours the
# terminal supports.  Keeping the art as text instead of pre-rendered escape
# sequences removes the four near-identical copies the old file carried.

BANNER_ROWS = (
    "                                                  ",
    " ▐██  ▐██▐██▐██████▐██  ▐██       ▐██████▐██   ▐██",
    " ▐███▐███▐██  ▐██  ▐███▐███       ▐██    ▐██   ▐██",
    " ▐██▐█▐██▐██  ▐██  ▐██▐█▐██▐██████▐██    ▐██   ▐██",
    " ▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██    ▐██   ▐██",
    " ▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██████▐█████▐██",
    "                                                  ",
)

BANNER_PALETTES = {
    "truecolor": {
        "base": "\x1b[38;2;0;0;0m",
        "white": "\x1b[38;2;255;255;255m",
        "orange": "\x1b[38;2;255;119;0m",
    },
    "256": {
        "base": "\x1b[38;5;16m",
        "white": "\x1b[38;5;231m",
        "orange": "\x1b[38;5;208m",
    },
    "16": {
        "base": "\x1b[30m",
        "white": "\x1b[97m",
        "orange": "\x1b[91m",
    },
}


def detect_banner_mode(color_setting: str) -> str:
    """Return ``plain``, ``16``, ``256`` or ``truecolor`` for the banner."""
    if (
        color_setting == "never"
        or "NO_COLOR" in os.environ
        or os.environ.get("TERM") == "dumb"
    ):
        return "plain"
    if color_setting == "auto" and not sys.stdout.isatty():
        return "plain"
    if os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
        return "truecolor"
    if "256color" in os.environ.get("TERM", ""):
        return "256"
    return "16"


def render_banner(mode: str) -> str:
    """Render the logo using the requested colour depth."""
    if mode == "plain":
        return "\n".join(BANNER_ROWS)

    palette = BANNER_PALETTES[mode]
    lines = []
    for row in BANNER_ROWS:
        parts = [palette["base"]]
        current = "base"
        for char in row:
            if char == "▐":
                color = "white"
            elif char == "█":
                color = "orange"
            else:
                color = "base"
            if color != current:
                parts.append(palette[color])
                current = color
            parts.append(char)
        parts.append(ANSI_RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class ConfigError(Exception):
    """Raised when the configuration is missing or invalid."""


@dataclass
class Config:
    base_url: str = DEFAULT_BASE_URL
    username: str = ""
    password: str = ""
    activation_code: str = ""
    user_token: str = ""
    hub_token: str = ""
    user_token_expires_at: str = ""
    hub_token_expires_at: str = ""
    gateway_id: str = ""
    device_id: str = "pico-001"
    # Extra devices to read alongside device_id (multi-device reads).
    device_ids: list[str] = field(default_factory=list)
    limit: int = 50
    timeout: float = 15.0
    # If set, read responses are also saved as JSON files in this directory.
    export_dir: str = ""
    measurements_payload: dict[str, Any] = field(default_factory=dict)
    alerts_payload: dict[str, Any] = field(default_factory=dict)
    # Unknown keys are kept so loading/saving never destroys user data.
    extra: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Config":
        known = {item.name for item in fields(cls) if item.name != "extra"}
        kwargs = {key: raw[key] for key in known if key in raw}
        extra = {key: value for key, value in raw.items() if key not in known}
        return cls(**kwargs, extra=extra)

    def to_dict(self) -> dict[str, Any]:
        data = dict(self.extra)
        for item in fields(self):
            if item.name != "extra":
                data[item.name] = getattr(self, item.name)
        return data


DEFAULT_CONFIG = Config().to_dict()

ENV_OVERRIDES = {
    "MITM_BASE_URL": "base_url",
    "MITM_USERNAME": "username",
    "MITM_PASSWORD": "password",
    "MITM_ACTIVATION_CODE": "activation_code",
    "MITM_USER_TOKEN": "user_token",
    "MITM_HUB_TOKEN": "hub_token",
    "MITM_GATEWAY_ID": "gateway_id",
    "MITM_DEVICE_ID": "device_id",
    "MITM_LIMIT": "limit",
    "MITM_TIMEOUT": "timeout",
}


def validate_config(config: Config) -> None:
    """Normalise and validate a config, raising ConfigError on bad values."""
    if not isinstance(config.base_url, str) or not config.base_url.strip():
        raise ConfigError("base_url must be a non-empty string.")
    config.base_url = config.base_url.strip().rstrip("/")
    parsed = urlparse(config.base_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ConfigError("base_url must be a valid http(s) URL.")

    for name in (
        "username",
        "password",
        "activation_code",
        "user_token",
        "hub_token",
        "user_token_expires_at",
        "hub_token_expires_at",
        "gateway_id",
        "device_id",
        "export_dir",
    ):
        if not isinstance(getattr(config, name), str):
            raise ConfigError(f"{name} must be a string.")

    if not isinstance(config.device_ids, list) or not all(
        isinstance(item, str) for item in config.device_ids
    ):
        raise ConfigError("device_ids must be a list of strings.")
    # Drop blanks/duplicates, keep order (device_id itself is added later).
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in config.device_ids:
        item = item.strip()
        if item and item not in seen:
            seen.add(item)
            cleaned.append(item)
    config.device_ids = cleaned

    # Server normalises activation codes to upper-case; do the same here so
    # the saved value matches what the server expects.
    if config.activation_code:
        config.activation_code = config.activation_code.strip().upper()

    try:
        config.limit = int(config.limit)
    except (TypeError, ValueError) as error:
        raise ConfigError("limit must be an integer.") from error
    # /api/get-data only accepts 1..100 (server rejects anything else).
    if not 1 <= config.limit <= 100:
        raise ConfigError("limit must be between 1 and 100.")

    try:
        config.timeout = float(config.timeout)
    except (TypeError, ValueError) as error:
        raise ConfigError("timeout must be a number.") from error
    if config.timeout <= 0:
        raise ConfigError("timeout must be greater than zero.")

    for name in ("measurements_payload", "alerts_payload"):
        if not isinstance(getattr(config, name), dict):
            raise ConfigError(f"{name} must be a JSON object.")


def save_config(config: Config, path: Path) -> None:
    """Write the config atomically and keep it readable only by the user."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(
            json.dumps(config.to_dict(), indent=4, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, path)
        if os.name != "nt":
            try:
                path.chmod(0o600)
            except OSError:
                pass
    except OSError as error:
        raise ConfigError(f"Could not write {path}: {error}") from error


def load_config(path: Path) -> tuple[Config, bool]:
    """Load the config, creating a default file when needed.

    Returns the effective config (including environment overrides) and whether
    a new file was created.  Environment overrides are never written to disk.
    """
    created = False
    if not path.exists():
        save_config(Config(), path)
        created = True

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ConfigError(f"{path} is not valid JSON: {error}") from error
    except OSError as error:
        raise ConfigError(f"Could not read {path}: {error}") from error

    if not isinstance(raw, dict):
        raise ConfigError(f"{path} must contain a JSON object.")

    merged = dict(DEFAULT_CONFIG)
    merged.update(raw)
    config = Config.from_dict(merged)

    for env_name, attribute in ENV_OVERRIDES.items():
        value = os.environ.get(env_name)
        if value is not None:
            setattr(config, attribute, value)

    validate_config(config)
    return config, created


def mask_token(token: str) -> str:
    if not token:
        return "(empty)"
    if len(token) < 16:
        return "********"
    return f"{token[:10]}...{token[-6:]}"


def redact(value: Any) -> Any:
    """Return a copy of a JSON-like value with secrets masked for display."""
    sensitive = {
        "password",
        "activation_code",
        "token",
        "access_token",
        "refresh_token",
        "authorization",
        "secret",
    }
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in sensitive and isinstance(item, str):
                if key.lower() in ("password", "activation_code"):
                    result[key] = "********"
                else:
                    result[key] = mask_token(item)
            else:
                result[key] = redact(item)
        return result
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def masked_config(config: Config) -> dict[str, Any]:
    display = redact(config.to_dict())
    display["password"] = "********" if config.password else "(empty)"
    display["activation_code"] = "********" if config.activation_code else "(empty)"
    display["user_token"] = mask_token(config.user_token)
    display["hub_token"] = mask_token(config.hub_token)
    return display


# ---------------------------------------------------------------------------
# HTTP client
# ---------------------------------------------------------------------------


@dataclass
class ApiResponse:
    status: int
    elapsed_ms: float
    data: Any
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status < 300


def build_headers(token: str | None = None, body: Any = None) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "User-Agent": f"ShowCase/{__version__}",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    return headers


def _status_hint(status: int) -> str | None:
    """Return a short, friendly explanation for common server status codes."""
    hints = {
        401: "Check your token — it may be expired or revoked. Try logging in again.",
        403: "Forbidden — hub limit (max 3 gateways) or gateway inactive.",
        404: "Not found — device/sensor/gateway does not exist. There is no device-creation endpoint yet.",
        409: "Conflict — username already exists, or hub limit reached on rotate.",
        413: "Request body too large (max 64 KB).",
        422: "Validation failed — check sensor unit matches TiDB, or severity is info/warning/critical.",
        423: "Feature disabled on server (allow_login / allow_registration / allow_sensor_* flag).",
        429: "Rate limited — wait 60s and retry (auth: 60/min, api: 120/min).",
    }
    return hints.get(status)


class MitmClient:
    """Thin requests wrapper with sane timeouts and safe GET retries."""

    def __init__(
        self,
        base_url: str,
        timeout: float = 15.0,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()
        retry = Retry(
            total=2,
            connect=2,
            read=0,
            status=1,
            backoff_factor=0.3,
            status_forcelist=(502, 503, 504),
            allowed_methods=frozenset(("GET", "HEAD")),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def close(self) -> None:
        self.session.close()

    def request(
        self,
        method: str,
        path: str,
        token: str | None = None,
        body: Any = None,
    ) -> ApiResponse:
        url = f"{self.base_url}{path}"
        start = time.perf_counter()
        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=build_headers(token, body),
                json=body,
                timeout=self.timeout,
            )
        except requests.RequestException as error:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ApiResponse(
                status=0,
                elapsed_ms=elapsed_ms,
                data={"request_error": str(error)},
                error=str(error),
            )

        elapsed_ms = (time.perf_counter() - start) * 1000
        try:
            data = response.json()
        except ValueError:
            data = response.text
        return ApiResponse(response.status_code, elapsed_ms, data)


# ---------------------------------------------------------------------------
# Console output
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Palette:
    info: str = ""
    success: str = ""
    warning: str = ""
    error: str = ""
    user: str = ""
    muted: str = ""
    bright: str = ""
    reset: str = ""

    @classmethod
    def create(cls, enabled: bool) -> "Palette":
        if not enabled:
            return cls()
        return cls(
            info=colorama.Fore.CYAN,
            success=colorama.Fore.GREEN,
            warning=colorama.Fore.YELLOW,
            error=colorama.Fore.RED,
            user=colorama.Fore.LIGHTBLUE_EX,
            muted=colorama.Fore.LIGHTBLACK_EX,
            bright=colorama.Style.BRIGHT,
            reset=colorama.Style.RESET_ALL,
        )


class Console:
    def __init__(self, banner_mode: str, assume_yes: bool = False) -> None:
        self.banner_mode = banner_mode
        self.palette = Palette.create(banner_mode != "plain")
        self.interactive = not assume_yes and sys.stdin.isatty()

    # -- basic output -----------------------------------------------------
    def _paint(self, message: str, color: str) -> None:
        if color:
            print(f"{color}{message}{self.palette.reset}")
        else:
            print(message)

    def info(self, message: str) -> None:
        self._paint(message, self.palette.info)

    def success(self, message: str) -> None:
        self._paint(message, self.palette.success)

    def warning(self, message: str) -> None:
        self._paint(message, self.palette.warning)

    def error(self, message: str) -> None:
        self._paint(message, self.palette.error)

    def muted(self, message: str) -> None:
        self._paint(message, self.palette.muted)

    def banner(self) -> None:
        print(render_banner(self.banner_mode))

    # -- prompts ----------------------------------------------------------
    def pause(self, message: str) -> bool:
        """Wait for Enter; return False when the user cancels."""
        if not self.interactive:
            return True
        try:
            input(message)
        except (KeyboardInterrupt, EOFError):
            print()
            self.warning("[CANCELLED]")
            return False
        return True

    def wait(self) -> bool:
        return self.pause(
            f"\n{self.palette.muted}Press Enter to continue...{self.palette.reset}"
        )

    # -- request/response cells ------------------------------------------
    def show_request(
        self,
        cell_num: int,
        title: str,
        method: str,
        url: str,
        headers: dict[str, str] | None = None,
        body: Any = None,
    ) -> None:
        p = self.palette
        print(f"\n{p.info}{p.bright}In [{cell_num}]: {title}{p.reset}")
        print(f"{p.muted}{'─' * 70}{p.reset}")
        print(f"  {p.bright}{method}{p.reset} {url}")

        if headers:
            display_headers = {}
            for key, value in headers.items():
                if key.lower() == "authorization":
                    scheme, _, token = value.partition(" ")
                    display_headers[key] = f"{scheme} {mask_token(token)}"
                else:
                    display_headers[key] = value
            print(f"  {p.muted}Headers:{p.reset} {json.dumps(display_headers)}")

        if body is not None:
            formatted = json.dumps(redact(body), indent=4, ensure_ascii=False, default=str)
            indented = "\n".join(f"  {line}" for line in formatted.splitlines())
            print(f"  {p.muted}Payload:{p.reset}\n{indented}")

        print(f"{p.muted}{'─' * 70}{p.reset}")

    def show_response(self, cell_num: int, response: ApiResponse) -> None:
        p = self.palette
        if response.status == 0:
            color, status_text = p.error, "REQUEST FAILED"
        elif 200 <= response.status < 300:
            color, status_text = p.success, f"HTTP {response.status}"
        elif 400 <= response.status < 500:
            color, status_text = p.warning, f"HTTP {response.status}"
        else:
            color, status_text = p.error, f"HTTP {response.status}"

        print(
            f"{color}{p.bright}Out[{cell_num}]: {status_text}{p.reset} "
            f"{p.muted}({response.elapsed_ms:.0f} ms){p.reset}"
        )
        print(f"{p.muted}{'─' * 70}{p.reset}")

        display_data = redact(response.data)
        if isinstance(display_data, (dict, list)):
            formatted = json.dumps(display_data, indent=4, ensure_ascii=False, default=str)
        elif display_data == "":
            formatted = "(empty response)"
        else:
            formatted = str(display_data)

        for line in formatted.splitlines():
            print(f"  {line}")
        print(f"{p.muted}{'─' * 70}{p.reset}")


# ---------------------------------------------------------------------------
# Demo operations
# ---------------------------------------------------------------------------


def default_demo_payload(payload_key: str) -> dict[str, Any]:
    if payload_key == "measurements_payload":
        return {"1": {"sensor": "light", "value": 350, "unit": "lux"}}
    if payload_key == "alerts_payload":
        return {
            "1": {
                "alert_type": "demo_alert",
                "description": "Demo alert generated by ShowCase",
                "severity": "warning",
            }
        }
    raise ValueError(f"Unknown payload key: {payload_key}")


def build_sensor_envelope(
    action: str, device_id: str, payloads: dict[str, Any]
) -> dict[str, Any]:
    return {
        "version": "1.0",
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "device": {"id": device_id},
        "action": action,
        "payloads": payloads,
    }


class ShowcaseApp:
    def __init__(
        self,
        config: Config,
        client: MitmClient,
        console: Console,
        config_path: Path,
    ) -> None:
        self.config = config
        self.client = client
        self.console = console
        self.config_path = config_path
        self.execution_count = 0

    @property
    def palette(self) -> Palette:
        return self.console.palette

    # -- helpers ----------------------------------------------------------
    def _save(self) -> bool:
        try:
            save_config(self.config, self.config_path)
            return True
        except ConfigError as error:
            self.console.error(f"[ERROR] {error}")
            return False

    def _require_credentials(self) -> bool:
        if not self.config.username or not self.config.password:
            self.console.error(
                f"[ERROR] Add username and password to {self.config_path.name}, or set "
                "MITM_USERNAME and MITM_PASSWORD."
            )
            return False
        return True

    def _require_user_token(self) -> str | None:
        if not self.config.user_token:
            self.console.error("[ERROR] No user token. Login first.")
            return None
        return self.config.user_token

    def _require_hub_token(self) -> str | None:
        if not self.config.hub_token:
            self.console.error("[ERROR] No hub token. Register a gateway first.")
            return None
        return self.config.hub_token

    def _payload_for(self, attribute: str) -> dict[str, Any]:
        payloads = getattr(self.config, attribute)
        if isinstance(payloads, dict) and payloads:
            return payloads

        payloads = default_demo_payload(attribute)
        setattr(self.config, attribute, payloads)
        self.console.warning(
            f"[INFO] {attribute} was empty. Added a demo payload to {self.config_path.name}."
        )
        if attribute == "measurements_payload":
            self.console.warning(
                "[INFO] Make sure this sensor exists in TiDB with the configured "
                "unit before sending."
            )
        self._save()
        return payloads

    def run_request(
        self,
        title: str,
        method: str,
        path: str,
        token: str | None = None,
        body: Any = None,
    ) -> ApiResponse | None:
        """Preview, confirm and send one request.  None means cancelled."""
        p = self.palette
        prompt = (
            f"\n{p.info}[NEXT UP] {title}{p.reset}\n"
            f"{p.user}[ENTER] Show request...{p.reset}"
        )
        if not self.console.pause(prompt):
            return None

        self.execution_count += 1
        cell_num = self.execution_count
        url = f"{self.client.base_url}{path}"
        self.console.show_request(
            cell_num, title, method, url, build_headers(token, body), body
        )

        if not self.console.pause(f"\n{p.user}[ENTER] Send request...{p.reset}"):
            return None

        response = self.client.request(method, path, token=token, body=body)
        self.console.show_response(cell_num, response)
        hint = _status_hint(response.status)
        if hint and not response.ok:
            self.console.warning(f"[HINT] {hint}")
        return response

    # -- individual commands ---------------------------------------------
    def health(self) -> bool:
        response = self.run_request("Health Check (liveness)", "GET", "/health/live")
        return response is not None and response.ok

    def health_full(self) -> bool:
        """Authenticated DB health check (GET /health, cached 15s server-side)."""
        token = self._require_user_token()
        if token is None:
            # /health also accepts a hub token via loginValidation, but the
            # user token is the documented choice — fall back gracefully.
            token = self._require_hub_token()
            if token is None:
                return False
        response = self.run_request(
            "Health Check (full, DB)", "GET", "/health", token=token
        )
        return response is not None and response.ok

    def register_user(self) -> bool:
        if not self._require_credentials():
            return False
        if not self.config.activation_code:
            self.console.error(
                f"[ERROR] activation_code is empty. Add it to {self.config_path.name}, or set "
                "MITM_ACTIVATION_CODE. Format: XXXX-XXXX-XXXX (e.g. ABCD-1234-EFGH). "
                "Registration requires a valid, unused activation code."
            )
            return False
        response = self.run_request(
            "Register User",
            "POST",
            "/auth/register",
            body={
                "username": self.config.username,
                "password": self.config.password,
                "activation_code": self.config.activation_code,
            },
        )
        if response is None:
            return False
        if response.ok:
            self.console.success("[SUCCESS] User registered.")
            # The activation code is consumed server-side; clear it locally so
            # it is not accidentally reused.
            self.config.activation_code = ""
            self._save()
            return True
        self.console.error("[ERROR] Registration failed. See the response above.")
        return False

    def login_user(self) -> bool:
        if not self._require_credentials():
            return False
        response = self.run_request(
            "User Login",
            "POST",
            "/auth/login/user",
            body={
                "username": self.config.username,
                "password": self.config.password,
            },
        )
        if response is None:
            return False

        token = response.data.get("token") if isinstance(response.data, dict) else None
        if response.ok and isinstance(token, str) and token:
            self.config.user_token = token
            expires_at = response.data.get("expires_at") if isinstance(response.data, dict) else None
            if isinstance(expires_at, str) and expires_at:
                self.config.user_token_expires_at = expires_at
            if self._save():
                self.console.success(
                    f"[SUCCESS] Saved user token to {self.config_path.name}."
                )
                if self.config.user_token_expires_at:
                    self.console.info(
                        f"[INFO] User token expires at {self.config.user_token_expires_at}."
                    )
            return True

        self.console.error(
            "[ERROR] Login failed. Check your credentials and the response above."
        )
        return False

    def register_gateway(self) -> bool:
        token = self._require_user_token()
        if token is None:
            return False

        self.console.warning(
            "[WARNING] This creates a new gateway. Existing devices are not moved to it."
        )
        response = self.run_request(
            "Register Gateway", "POST", "/auth/login/hub", token=token
        )
        if response is None:
            return False

        data = response.data if isinstance(response.data, dict) else {}
        hub_token = data.get("token")
        if response.ok and isinstance(hub_token, str) and hub_token:
            self.config.hub_token = hub_token
            self.config.gateway_id = str(data.get("gateway_id", "") or "")
            expires_at = data.get("expires_at")
            if isinstance(expires_at, str) and expires_at:
                self.config.hub_token_expires_at = expires_at
            if self._save():
                self.console.success(
                    f"[SUCCESS] Saved hub token and gateway ID to {self.config_path.name}."
                )
                if self.config.hub_token_expires_at:
                    self.console.info(
                        f"[INFO] Hub token expires at {self.config.hub_token_expires_at}."
                    )
            self.console.info(
                "[INFO] Add the device and its sensors to TiDB before sending data."
            )
            return True

        self.console.error(
            "[ERROR] Gateway registration failed. See the response above."
        )
        return False

    def list_gateways(self) -> bool:
        token = self._require_user_token()
        if token is None:
            return False
        response = self.run_request(
            "List Gateways", "POST", "/auth/gateway/list", token=token
        )
        return response is not None and response.ok

    def revoke_gateway(self, gateway_id: str | None = None) -> bool:
        token = self._require_user_token()
        if token is None:
            return False
        target = gateway_id or self.config.gateway_id
        if not target:
            self.console.error(
                f"[ERROR] No gateway_id. Set gateway_id in {self.config_path.name} or pass "
                "--gateway-id."
            )
            return False
        self.console.warning(
            "[WARNING] Revoking disables this gateway immediately. "
            "Its hub token stops working."
        )
        response = self.run_request(
            "Revoke Gateway",
            "POST",
            "/auth/gateway/revoke",
            token=token,
            body={"gateway_id": target},
        )
        if response is None:
            return False
        if response.ok:
            self.console.success("[SUCCESS] Gateway revoked.")
            if target == self.config.gateway_id:
                self.config.hub_token = ""
                self.config.hub_token_expires_at = ""
                self.config.gateway_id = ""
                self._save()
                self.console.info(
                    f"[INFO] Cleared the revoked gateway from {self.config_path.name}."
                )
            return True
        self.console.error("[ERROR] Gateway revoke failed. See the response above.")
        return False

    def rotate_gateway(self, gateway_id: str | None = None) -> bool:
        token = self._require_user_token()
        if token is None:
            return False
        target = gateway_id or self.config.gateway_id
        if not target:
            self.console.error(
                f"[ERROR] No gateway_id. Set gateway_id in {self.config_path.name} or pass "
                "--gateway-id."
            )
            return False
        self.console.warning(
            "[WARNING] Rotating issues a new hub token. The old hub token "
            "stops working immediately."
        )
        response = self.run_request(
            "Rotate Gateway Token",
            "POST",
            "/auth/gateway/rotate",
            token=token,
            body={"gateway_id": target},
        )
        if response is None:
            return False
        data = response.data if isinstance(response.data, dict) else {}
        new_token = data.get("token")
        if response.ok and isinstance(new_token, str) and new_token:
            self.config.hub_token = new_token
            self.config.gateway_id = str(data.get("gateway_id", target) or target)
            expires_at = data.get("expires_at")
            if isinstance(expires_at, str) and expires_at:
                self.config.hub_token_expires_at = expires_at
            if self._save():
                self.console.success(
                    f"[SUCCESS] Saved rotated hub token to {self.config_path.name}."
                )
                if self.config.hub_token_expires_at:
                    self.console.info(
                        f"[INFO] New hub token expires at {self.config.hub_token_expires_at}."
                    )
            return True
        self.console.error("[ERROR] Gateway rotate failed. See the response above.")
        return False

    def send_measurements(self) -> bool:
        return self._send_sensor_data(
            "sensor.measurement",
            "Send Sensor Measurements (DMZ -> Worker -> TiDB)",
            "measurements_payload",
        )

    def send_alerts(self) -> bool:
        return self._send_sensor_data(
            "sensor.alert",
            "Send Sensor Alerts (DMZ -> Worker -> TiDB)",
            "alerts_payload",
        )

    def _send_sensor_data(self, action: str, title: str, attribute: str) -> bool:
        token = self._require_hub_token()
        if token is None:
            return False
        if not self.config.device_id:
            self.console.error(f"[ERROR] device_id is empty in {self.config_path.name}.")
            return False

        body = build_sensor_envelope(
            action, self.config.device_id, self._payload_for(attribute)
        )
        response = self.run_request(
            title, "POST", "/api/sensor-data", token=token, body=body
        )
        return response is not None and response.ok

    def _effective_devices(self) -> list[str]:
        """All devices to read: device_id plus any extras in device_ids."""
        devices: list[str] = []
        for candidate in [self.config.device_id, *self.config.device_ids]:
            if candidate and candidate not in devices:
                devices.append(candidate)
        return devices

    def get_measurements(self) -> bool:
        return self._get_all_devices(
            "sensor.measurement", "Read Measurements (Tkinter -> Worker -> TiDB)"
        )

    def get_alerts(self) -> bool:
        return self._get_all_devices(
            "sensor.alert", "Read Alerts (Tkinter -> Worker -> TiDB)"
        )

    def read_all(self) -> bool:
        """Fetch measurements AND alerts for every configured device."""
        self.console.info(
            "[INFO] Reading all data: measurements + alerts for "
            f"{len(self._effective_devices())} device(s)."
        )
        ok = True
        for action, label in (
            ("sensor.measurement", "measurements"),
            ("sensor.alert", "alerts"),
        ):
            if not self._get_all_devices(action, f"Read {label}"):
                ok = False
        if ok:
            self.console.success("[SUCCESS] Read all data.")
        else:
            self.console.error("[ERROR] One or more reads failed. See above.")
        return ok

    def _get_all_devices(self, action: str, title: str) -> bool:
        devices = self._effective_devices()
        if not devices:
            self.console.error(f"[ERROR] device_id is empty in {self.config_path.name}.")
            return False
        if len(devices) > 1:
            self.console.info(
                f"[INFO] Reading {len(devices)} devices: {', '.join(devices)}"
            )
        ok = True
        for device_id in devices:
            suffix = f" [{device_id}]" if len(devices) > 1 else ""
            if not self._get_sensor_data(action, f"{title}{suffix}", device_id):
                ok = False
        return ok

    def _get_sensor_data(
        self, action: str, title: str, device_id: str | None = None
    ) -> bool:
        token = self._require_user_token()
        if token is None:
            return False
        if not self.config.gateway_id:
            self.console.error("[ERROR] No gateway_id. Register a gateway first.")
            return False
        target = device_id or self.config.device_id
        if not target:
            self.console.error(f"[ERROR] device_id is empty in {self.config_path.name}.")
            return False

        body = {
            "version": "1.0",
            "action": action,
            "gateway_id": self.config.gateway_id,
            "device": {"id": target},
            "limit": self.config.limit,
        }
        response = self.run_request(
            title, "POST", "/api/get-data", token=token, body=body
        )
        if response is not None and response.ok:
            self._export_response(target, action, response.data)
        return response is not None and response.ok

    def _export_response(self, device_id: str, action: str, data: Any) -> None:
        """Save a read response as JSON when export_dir is configured."""
        if not self.config.export_dir:
            return
        safe_device = device_id.replace("/", "_").replace("\\", "_")
        kind = "measurements" if action == "sensor.measurement" else "alerts"
        try:
            export_path = Path(self.config.export_dir)
            export_path.mkdir(parents=True, exist_ok=True)
            target = export_path / f"{safe_device}_{kind}.json"
            target.write_text(
                json.dumps(data, indent=4, ensure_ascii=False, default=str) + "\n",
                encoding="utf-8",
            )
            self.console.success(f"[EXPORT] Saved {target}")
        except OSError as error:
            self.console.error(f"[ERROR] Could not write export file: {error}")

    def show_config(self) -> None:
        p = self.palette
        print(f"\n{p.bright}Effective configuration ({self.config_path}):{p.reset}")
        print(json.dumps(masked_config(self.config), indent=4, ensure_ascii=False))
        print(
            f"{p.muted}Environment variables override the file; "
            f"tokens are refreshed by login/gateway commands.{p.reset}"
        )

    # -- full demo --------------------------------------------------------
    def run_full_demo(self) -> bool:
        c = self.console
        c.info("[DEMO] Starting full MITM loop.")
        c.info(
            "[DEMO] The CLI sends sample data to the Worker, stores it in TiDB, "
            "then reads it back."
        )
        c.warning("[INFO] The device and its sensors must already exist in TiDB.")
        c.info(
            "[INFO] Demo uses login (not register), so no activation code is needed. "
            "Use 'register' separately if you need a new account."
        )

        if not self._require_credentials():
            c.error("[STOPPED] Credentials are required for the full demo.")
            return False

        if not self.health():
            c.error("[STOPPED] Health check failed.")
            return False

        if not self.login_user():
            c.error("[STOPPED] User login failed.")
            return False

        if not self.config.hub_token or not self.config.gateway_id:
            c.info("[DEMO] No saved gateway found. Registering one now.")
            if not self.register_gateway():
                c.error("[STOPPED] Gateway registration failed.")
                return False
        else:
            c.info("[INFO] Reusing the saved gateway. No new gateway will be created.")

        steps = (
            (
                "1/4",
                "Sending a fake sensor measurement.",
                self.send_measurements,
                "Measurement sending failed. Check that the device and sensor "
                "exist in TiDB and that the sensor unit matches.",
            ),
            (
                "2/4",
                "Sending a fake sensor alert.",
                self.send_alerts,
                "Alert sending failed. Check that the device exists and is "
                "linked to this gateway.",
            ),
            (
                "3/4",
                "Reading stored measurements back from TiDB.",
                self.get_measurements,
                "Reading measurements failed.",
            ),
            (
                "4/4",
                "Reading stored alerts back from TiDB.",
                self.get_alerts,
                "Reading alerts failed.",
            ),
        )

        for number, description, action, failure_message in steps:
            c.info(f"\n[DEMO] {number} - {description}")
            if not action():
                c.error(f"[STOPPED] {failure_message}")
                return False

        c.success("\n[DEMO] Full loop completed successfully.")
        c.success(
            "[DEMO] Sample data was sent to the Worker, stored in TiDB, and read back."
        )
        return True


# ---------------------------------------------------------------------------
# CLI / interactive menu
# ---------------------------------------------------------------------------


def menu_items(app: ShowcaseApp) -> list[tuple[str, str, Callable[[], Any]]]:
    return [
        ("1", "Demonstrate the full loop", app.run_full_demo),
        ("2", "Check server health (liveness)", app.health),
        ("3", "Check server health (full DB, auth)", app.health_full),
        ("4", "Register user (needs activation code)", app.register_user),
        ("5", "Login user", app.login_user),
        ("6", "Register gateway", app.register_gateway),
        ("7", "List gateways", app.list_gateways),
        ("8", "Revoke gateway", app.revoke_gateway),
        ("9", "Rotate gateway token", app.rotate_gateway),
        ("a", "Send sensor measurements", app.send_measurements),
        ("b", "Send sensor alerts", app.send_alerts),
        ("c", "Retrieve measurements", app.get_measurements),
        ("d", "Retrieve alerts", app.get_alerts),
        ("e", "Read all data (measurements + alerts)", app.read_all),
    ]


def clear_terminal() -> None:
    if not sys.stdout.isatty():
        return
    os.system("cls" if os.name == "nt" else "clear")


def print_menu(app: ShowcaseApp) -> None:
    p = app.console.palette
    config = app.config
    print(f"\n{p.bright}=== MITM-CLI ==={p.reset}")
    print(
        f"Target: {p.info}{config.base_url}{p.reset} | "
        f"Device: {p.info}{config.device_id or '(not set)'}{p.reset}"
    )
    print(
        f"Tokens: user={p.warning}{mask_token(config.user_token)}{p.reset} | "
        f"hub={p.warning}{mask_token(config.hub_token)}{p.reset}"
    )
    if config.gateway_id:
        print(f"Gateway: {p.info}{config.gateway_id}{p.reset}")
    if config.user_token_expires_at:
        print(f"User token expires: {p.muted}{config.user_token_expires_at}{p.reset}")
    if config.hub_token_expires_at:
        print(f"Hub token expires: {p.muted}{config.hub_token_expires_at}{p.reset}")
    print()
    for key, label, _ in menu_items(app):
        print(f"  [{p.user}{key}{p.reset}] {label}")
    print(f"  [{p.user}v{p.reset}] View effective config")
    print(f"  [{p.user}0{p.reset}] Exit")


def run_menu(app: ShowcaseApp) -> int:
    if not sys.stdin.isatty():
        app.console.error(
            "[ERROR] No command provided and stdin is not interactive."
        )
        app.console.info("Run 'python main.py --help' to see available commands.")
        return 2

    actions = {key: action for key, _, action in menu_items(app)}
    while True:
        clear_terminal()
        app.console.banner()
        print_menu(app)

        try:
            choice = input(
                f"\n{app.console.palette.user}Select an option: "
                f"{app.console.palette.reset}"
            ).strip().lower()
        except KeyboardInterrupt:
            print()
            continue
        except EOFError:
            print()
            break

        if choice in ("0", "q", "exit"):
            break
        if choice == "v":
            app.show_config()
        elif choice in actions:
            actions[choice]()
        else:
            app.console.error("[ERROR] Unknown option.")

        app.console.wait()

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="showcase",
        description=(
            "Demonstrate the MITM server API: authenticate, register a gateway, "
            "send sensor data, and read it back."
        ),
        epilog=(
            "examples:\n"
            "  python main.py                    interactive menu\n"
            "  python main.py --yes demo         run the full loop without prompts\n"
            "  python main.py health             run one step\n"
            "  python main.py --base-url http://localhost:8787 health\n"
            "  python main.py --activation-code XXXX-XXXX-XXXX register\n"
            "  python main.py gateways           list your gateways\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(os.environ.get("MITM_CONFIG") or DEFAULT_CONFIG_PATH),
        help="path to config.json (default: %(default)s)",
    )
    parser.add_argument("--base-url", help="override base_url for this run")
    parser.add_argument("--device-id", help="override device_id for this run")
    parser.add_argument("--gateway-id", help="override gateway_id for this run")
    parser.add_argument(
        "--activation-code", help="override activation_code for this run"
    )
    parser.add_argument(
        "--export",
        metavar="DIR",
        help="save read responses as JSON files in DIR for this run",
    )
    parser.add_argument(
        "--timeout", type=float, help="request timeout in seconds (default: from config)"
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="do not ask for confirmation before sending requests",
    )
    parser.add_argument(
        "--color",
        choices=("auto", "always", "never"),
        default="auto",
        help="colour output (default: auto)",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    commands = {
        "demo": "run the full demonstration loop",
        "health": "check server health (liveness, no auth)",
        "health-full": "check server health (full DB check, requires token)",
        "register": "register a user (requires activation_code)",
        "login": "log in and save the user token",
        "gateway": "register a gateway and save the hub token",
        "gateways": "list your gateways",
        "gateway-revoke": "revoke a gateway",
        "gateway-rotate": "rotate a gateway hub token",
        "send-measurements": "send the configured measurement payload",
        "send-alerts": "send the configured alert payload",
        "get-measurements": "read stored measurements (all configured devices)",
        "get-alerts": "read stored alerts (all configured devices)",
        "read-all": "read measurements + alerts for all configured devices",
        "config": "show the effective configuration (secrets masked)",
    }
    for name, help_text in commands.items():
        subparsers.add_parser(name, help=help_text)

    # The run options also work after the command, so ``read-all --export out`` is
    # valid next to ``--export out read-all``. SUPPRESS keeps the top level value
    # when the option is not repeated on the subparser.
    repeats = (
        (("--base-url",), {}),
        (("--device-id",), {}),
        (("--gateway-id",), {}),
        (("--activation-code",), {}),
        (("--export",), {"metavar": "DIR"}),
        (("--timeout",), {"type": float}),
        (("--config",), {"type": Path}),
        (("-y", "--yes"), {"action": "store_true"}),
        (("--color",), {"choices": ("auto", "always", "never")}),
    )

    for sub in subparsers.choices.values():
        for flags, kwargs in repeats:
            sub.add_argument(*flags, default=argparse.SUPPRESS, help=argparse.SUPPRESS, **kwargs)
    return parser


def _show_config(app: ShowcaseApp) -> bool:
    app.show_config()
    return True


COMMANDS: dict[str, Callable[[ShowcaseApp], bool]] = {
    "demo": lambda app: app.run_full_demo(),
    "health": lambda app: app.health(),
    "health-full": lambda app: app.health_full(),
    "register": lambda app: app.register_user(),
    "login": lambda app: app.login_user(),
    "gateway": lambda app: app.register_gateway(),
    "gateways": lambda app: app.list_gateways(),
    "gateway-revoke": lambda app: app.revoke_gateway(),
    "gateway-rotate": lambda app: app.rotate_gateway(),
    "send-measurements": lambda app: app.send_measurements(),
    "send-alerts": lambda app: app.send_alerts(),
    "get-measurements": lambda app: app.get_measurements(),
    "get-alerts": lambda app: app.get_alerts(),
    "read-all": lambda app: app.read_all(),
    "config": _show_config,
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    colorama.init()
    console = Console(detect_banner_mode(args.color), assume_yes=args.yes)

    try:
        config, created = load_config(args.config)
        if args.base_url is not None:
            config.base_url = args.base_url
        if args.device_id is not None:
            config.device_id = args.device_id
        if args.gateway_id is not None:
            config.gateway_id = args.gateway_id
        if args.activation_code is not None:
            config.activation_code = args.activation_code
        if args.export is not None:
            config.export_dir = args.export
        if args.timeout is not None:
            config.timeout = args.timeout
        validate_config(config)
    except ConfigError as error:
        console.error(f"[ERROR] {error}")
        return 2

    if created:
        console.warning(
            f"[INFO] Created {args.config}. Fill in your username and password, "
            "or set MITM_USERNAME and MITM_PASSWORD. Registration also needs "
            "activation_code (MITM_ACTIVATION_CODE)."
        )

    client = MitmClient(config.base_url, config.timeout)
    app = ShowcaseApp(config, client, console, args.config)

    try:
        if args.command is None:
            return run_menu(app)
        return 0 if COMMANDS[args.command](app) else 1
    except KeyboardInterrupt:
        console.warning("\n[CANCELLED] Interrupted.")
        return 130
    except BrokenPipeError:
        # Downstream closed the pipe (e.g. ``showcase ... | head``).  Exit
        # quietly like other Unix tools instead of printing a traceback.
        try:
            sys.stdout.close()
        except OSError:
            pass
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    # Exit quietly when a downstream consumer closes the pipe early.
    try:
        sys.exit(main())
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
