import json
import os
import sys
import time
import uuid
import subprocess
import colorama
from datetime import datetime, timezone
import requests

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

colorama.init(autoreset=True)

#color config
C_INFO = colorama.Fore.CYAN
C_SUCCESS = colorama.Fore.GREEN
C_WARNING = colorama.Fore.YELLOW
C_ERROR = colorama.Fore.RED
C_COMMAND = colorama.Fore.BLUE
C_REASONING = colorama.Fore.MAGENTA
C_USER = colorama.Fore.LIGHTBLUE_EX
C_ASSISTANT = colorama.Fore.WHITE
C_MUTED = colorama.Fore.LIGHTBLACK_EX
C_RESET = colorama.Style.RESET_ALL

def print_truecolor_banner():
    print("\x1b[38;2;0;0;0m\x1b[49m                                                  \x1b[0m")
    print("\x1b[38;2;0;0;0m\x1b[49m \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██████\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m       ▐\x1b[38;2;255;119;0m\x1b[49m██████\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m   ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[0m")
    print("\x1b[38;2;0;0;0m\x1b[49m \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m███\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m███\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m  ▐\x1b[38;2;255;119;0m\x1b[49m███\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m███\x1b[38;2;255;255;255m\x1b[49m       ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m    ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m   ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[0m")
    print("\x1b[38;2;0;0;0m\x1b[49m \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m█\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m  ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m█\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██████\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m    ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m   ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[0m")
    print("\x1b[38;2;0;0;0m\x1b[49m \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m  ▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;0;0;0m\x1b[49m       \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m    ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m   ▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[0m")
    print("\x1b[38;2;0;0;0m\x1b[49m \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;255;255;255m\x1b[49m  ▐\x1b[38;2;255;119;0m\x1b[49m██  \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[38;2;0;0;0m\x1b[49m       \x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██████\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m█████\x1b[38;2;255;255;255m\x1b[49m▐\x1b[38;2;255;119;0m\x1b[49m██\x1b[0m")
    print("\x1b[38;2;0;0;0m\x1b[49m                                                  \x1b[0m")

def print_256_banner():
    print("\x1b[38;5;16m\x1b[49m                                                  \x1b[0m")
    print("\x1b[38;5;16m\x1b[49m \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██████\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m       ▐\x1b[38;5;208m\x1b[49m██████\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m   ▐\x1b[38;5;208m\x1b[49m██\x1b[0m")
    print("\x1b[38;5;16m\x1b[49m \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m███\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m███\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m  ▐\x1b[38;5;208m\x1b[49m███\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m███\x1b[38;5;231m\x1b[49m       ▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m    ▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m   ▐\x1b[38;5;208m\x1b[49m██\x1b[0m")
    print("\x1b[38;5;16m\x1b[49m \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m█\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m  ▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m█\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██████\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m    ▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m   ▐\x1b[38;5;208m\x1b[49m██\x1b[0m")
    print("\x1b[38;5;16m\x1b[49m \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m  ▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;16m\x1b[49m       \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m    ▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m   ▐\x1b[38;5;208m\x1b[49m██\x1b[0m")
    print("\x1b[38;5;16m\x1b[49m \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;231m\x1b[49m  ▐\x1b[38;5;208m\x1b[49m██  \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[38;5;16m\x1b[49m       \x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██████\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m█████\x1b[38;5;231m\x1b[49m▐\x1b[38;5;208m\x1b[49m██\x1b[0m")
    print("\x1b[38;5;16m\x1b[49m                                                  \x1b[0m")

def print_16_banner():
    print("\x1b[30m\x1b[49m                                                  \x1b[0m")
    print("\x1b[30m\x1b[49m \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██████\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m       ▐\x1b[91m\x1b[49m██████\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m   ▐\x1b[91m\x1b[49m██\x1b[0m")
    print("\x1b[30m\x1b[49m \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m███\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m███\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m  ▐\x1b[91m\x1b[49m███\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m███\x1b[97m\x1b[49m       ▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m    ▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m   ▐\x1b[91m\x1b[49m██\x1b[0m")
    print("\x1b[30m\x1b[49m \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m█\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m  ▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m█\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██████\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m    ▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m   ▐\x1b[91m\x1b[49m██\x1b[0m")
    print("\x1b[30m\x1b[49m \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m  ▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[30m\x1b[49m       \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m    ▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m   ▐\x1b[91m\x1b[49m██\x1b[0m")
    print("\x1b[30m\x1b[49m \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[97m\x1b[49m  ▐\x1b[91m\x1b[49m██  \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[30m\x1b[49m       \x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██████\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m█████\x1b[97m\x1b[49m▐\x1b[91m\x1b[49m██\x1b[0m")
    print("\x1b[30m\x1b[49m                                                  \x1b[0m")

def print_plain_banner():
    print("                                                  ")
    print(" ▐██  ▐██▐██▐██████▐██  ▐██       ▐██████▐██   ▐██")
    print(" ▐███▐███▐██  ▐██  ▐███▐███       ▐██    ▐██   ▐██")
    print(" ▐██▐█▐██▐██  ▐██  ▐██▐█▐██▐██████▐██    ▐██   ▐██")
    print(" ▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██    ▐██   ▐██")
    print(" ▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██████▐█████▐██")
    print("                                                  ")

def print_banner():
    if 'NO_COLOR' in os.environ or os.environ.get('TERM') == 'dumb':
        print_plain_banner()
    elif os.environ.get('COLORTERM') in ('truecolor', '24bit'):
        print_truecolor_banner()
    elif '256color' in os.environ.get('TERM', ''):
        print_256_banner()
    else:
        print_16_banner()

def clear_terminal():
    if sys.platform.startswith("win"):
        subprocess.run(["cmd", "/c", "cls"])
    elif sys.platform.startswith(("linux", "darwin")):
        subprocess.run(["clear"])
    else:
        print(C_ERROR + "[ERROR] Unsupported operating system. Please clear the terminal manually.")


DEFAULT_CONFIG = {
    "base_url": "https://mitm-server.5bus.workers.dev",
    "username": "",
    "password": "",
    "user_token": "",
    "hub_token": "",
    "gateway_id": "",
    "device_id": "pico-001",
    "limit": 50,
    "measurements_payload": {},
    "alerts_payload": {}
}


def load_config():
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG.copy())
        print(C_WARNING + "[INFO] Created config.json. Fill in your username and password.")

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read config.json: {error}") from error

    if not isinstance(config, dict):
        raise RuntimeError("config.json must contain a JSON object.")

    changed = False
    for key, value in DEFAULT_CONFIG.items():
        if key not in config:
            config[key] = value
            changed = True

    if changed:
        save_config(config)

    return config


def save_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as file:
        json.dump(config, file, indent=4)


def mask_token(token):
    if not token:
        return "(empty)"
    if len(token) < 16:
        return "********"
    return f"{token[:10]}...{token[-6:]}"


def safe_body(body):
    if not isinstance(body, dict):
        return body

    display = dict(body)
    if "password" in display:
        display["password"] = "********"
    return display


def safe_output(data):
    if isinstance(data, dict):
        display = dict(data)
        if "token" in display:
            display["token"] = mask_token(display["token"])
        return display
    return data


def print_cell_input(cell_num, title, method, url, headers=None, body=None):
    print(f"\n{C_INFO}{colorama.Style.BRIGHT}In [{cell_num}]: {title}{C_RESET}")
    print(f"{C_MUTED}{'─' * 70}{C_RESET}")
    print(f"  {colorama.Style.BRIGHT}{method}{C_RESET} {url}")

    if headers:
        display_headers = dict(headers)
        for key in list(display_headers):
            if key.lower() == "authorization":
                parts = display_headers[key].split(" ", 1)
                if len(parts) == 2:
                    display_headers[key] = f"{parts[0]} {mask_token(parts[1])}"
        print(f"  {C_MUTED}Headers:{C_RESET} {json.dumps(display_headers)}")

    if body is not None:
        formatted_body = json.dumps(safe_body(body), indent=4)
        indented_body = "\n".join(f"  {line}" for line in formatted_body.splitlines())
        print(f"  {C_MUTED}Payload:{C_RESET}\n{indented_body}")

    print(f"{C_MUTED}{'─' * 70}{C_RESET}")


def print_cell_output(cell_num, status_code, elapsed_ms, data):
    if 200 <= status_code < 300:
        color = C_SUCCESS
    elif 400 <= status_code < 500:
        color = C_WARNING
    else:
        color = C_ERROR

    print(f"{color}{colorama.Style.BRIGHT}Out[{cell_num}]: HTTP {status_code}{C_RESET} {C_MUTED}({elapsed_ms:.0f} ms){C_RESET}")
    print(f"{C_MUTED}{'─' * 70}{C_RESET}")

    display_data = safe_output(data)
    if isinstance(display_data, (dict, list)):
        formatted = json.dumps(display_data, indent=4)
    else:
        formatted = str(display_data)

    for line in formatted.splitlines():
        print(f"  {line}")

    print(f"{C_MUTED}{'─' * 70}{C_RESET}")


execution_count = 0
interrupted = False


def run_request(title, method, path, headers=None, body=None):
    global execution_count, interrupted
    execution_count += 1
    cell_num = execution_count

    try:
        config = load_config()
    except RuntimeError as error:
        print(C_ERROR + f"[ERROR] {error}")
        return 0, None

    base_url = config.get("base_url", "").rstrip("/")
    if not base_url:
        print(C_ERROR + "[ERROR] base_url is empty in config.json.")
        return 0, None

    url = f"{base_url}{path}"

    # Let the user know which request is coming before showing its details.
    try:
        input(f"\n{C_INFO}[NEXT UP] {title}{C_RESET}\n{C_USER}[ENTER] Show request...{C_RESET}")
    except KeyboardInterrupt:
        interrupted = True
        print(C_WARNING + "\n[CANCELLED] Request was not prepared.")
        return 0, None
    except EOFError:
        print(C_WARNING + "\n[CANCELLED] Request was not prepared.")
        return 0, None

    print_cell_input(cell_num, title, method, url, headers, body)

    try:
        input(f"\n{C_USER}[ENTER] Send request...{C_RESET}")
    except KeyboardInterrupt:
        interrupted = True
        print(C_WARNING + "\n[CANCELLED] Request was not sent.")
        return 0, None
    except EOFError:
        print(C_WARNING + "\n[CANCELLED] Request was not sent.")
        return 0, None

    start = time.perf_counter()
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            json=body,
            timeout=15
        )
        elapsed_ms = (time.perf_counter() - start) * 1000

        try:
            data = response.json()
        except ValueError:
            data = response.text

        print_cell_output(cell_num, response.status_code, elapsed_ms, data)
        return response.status_code, data

    except KeyboardInterrupt:
        interrupted = True
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(C_WARNING + f"\n[CANCELLED] Request interrupted after {elapsed_ms:.0f} ms.")
        return 0, None
    except requests.RequestException as error:
        elapsed_ms = (time.perf_counter() - start) * 1000
        print_cell_output(cell_num, 0, elapsed_ms, {"request_error": str(error)})
        return 0, None


def get_credentials():
    try:
        config = load_config()
    except RuntimeError as error:
        print(C_ERROR + f"[ERROR] {error}")
        return None

    if not config.get("username") or not config.get("password"):
        print(C_ERROR + "[ERROR] Add username and password to config.json first.")
        return None

    return config


def get_user_headers():
    config = load_config()
    token = config.get("user_token")
    if not token:
        print(C_ERROR + "[ERROR] No user token. Login first.")
        return None
    return {"Authorization": f"Bearer {token}"}


def get_hub_headers():
    config = load_config()
    token = config.get("hub_token")
    if not token:
        print(C_ERROR + "[ERROR] No hub token. Register a gateway first.")
        return None
    return {"Authorization": f"Bearer {token}"}


def cell_health():
    run_request("Health Check", "GET", "/health")


def cell_register_user():
    config = get_credentials()
    if config is None:
        return

    run_request(
        "Register User",
        "POST",
        "/auth/register",
        body={
            "username": config["username"],
            "password": config["password"]
        }
    )


def cell_login_user():
    config = get_credentials()
    if config is None:
        return False

    status, data = run_request(
        "User Login",
        "POST",
        "/auth/login/user",
        body={
            "username": config["username"],
            "password": config["password"]
        }
    )

    if status == 200 and isinstance(data, dict) and data.get("token"):
        config["user_token"] = data["token"]
        save_config(config)
        print(C_SUCCESS + "[SUCCESS] Saved user token to config.json.")
        return True

    return False


def cell_register_gateway():
    config = load_config()
    headers = get_user_headers()
    if headers is None:
        return False

    print(C_WARNING + "[WARNING] This creates a new gateway. Existing devices are not moved to it.")
    status, data = run_request(
        "Register Gateway",
        "POST",
        "/auth/login/hub",
        headers=headers
    )

    if status == 200 and isinstance(data, dict) and data.get("token"):
        config["hub_token"] = data["token"]
        config["gateway_id"] = data.get("gateway_id", "")
        save_config(config)
        print(C_SUCCESS + "[SUCCESS] Saved hub token and gateway ID to config.json.")
        print(C_INFO + "[INFO] Use option 10 or the full demo to provision the device and sensors.")
        return True

    return False


def get_demo_sensors(config):
    measurements = config.get("measurements_payload")
    if not isinstance(measurements, dict) or not measurements:
        measurements = default_demo_payload("measurements_payload")
        config["measurements_payload"] = measurements
        save_config(config)
        print(C_WARNING + "[INFO] Added a sample light measurement to config.json (350 lux).")

    sensors = {}
    for payload in measurements.values():
        if not isinstance(payload, dict):
            print(C_ERROR + "[ERROR] Every measurement payload must be a JSON object.")
            return None

        name = payload.get("sensor")
        unit = payload.get("unit")
        sensor_type = payload.get("sensor_type") or name

        if not isinstance(name, str) or not name.strip() or not isinstance(unit, str) or not unit.strip() or not isinstance(sensor_type, str) or not sensor_type.strip():
            print(C_ERROR + "[ERROR] Every measurement needs a sensor name and unit before it can be provisioned.")
            return None

        name = name.strip()
        unit = unit.strip()
        sensor_type = sensor_type.strip()

        if name in sensors and (sensors[name]["unit"] != unit or sensors[name]["sensor_type"] != sensor_type):
            print(C_ERROR + f"[ERROR] Sensor '{name}' has conflicting type or unit values in measurements_payload.")
            return None

        sensors[name] = {
            "name": name,
            "sensor_type": sensor_type,
            "unit": unit
        }

    return list(sensors.values())


def cell_provision_demo_device():
    config = load_config()
    headers = get_user_headers()
    if headers is None:
        return False

    if not config.get("gateway_id"):
        print(C_ERROR + "[ERROR] No gateway_id. Register a gateway first.")
        return False

    if not config.get("device_id"):
        print(C_ERROR + "[ERROR] device_id is empty in config.json.")
        return False

    sensors = get_demo_sensors(config)
    if not sensors:
        return False

    body = {
        "version": "1.0",
        "gateway_id": config["gateway_id"],
        "device": {
            "id": config["device_id"]
        },
        "sensors": sensors
    }

    status, data = run_request(
        "Provision Demo Device and Sensors",
        "POST",
        "/api/provision-device",
        headers=headers,
        body=body
    )

    if status == 200 and isinstance(data, dict):
        print(C_SUCCESS + "[SUCCESS] Device and sensors are ready in TiDB.")
        return True

    return False


def default_demo_payload(payload_key):
    if payload_key == "measurements_payload":
        return {
            "1": {
                "sensor": "light",
                "value": 350,
                "unit": "lux"
            }
        }

    if payload_key == "alerts_payload":
        return {
            "1": {
                "alert_type": "demo_alert",
                "description": "Demo alert generated by MITM-CLI",
                "severity": "warning"
            }
        }

    return {}


def send_sensor_data(action, title, payload_key):
    config = load_config()
    headers = get_hub_headers()
    if headers is None:
        return False

    payloads = config.get(payload_key)
    if not isinstance(payloads, dict) or not payloads:
        payloads = default_demo_payload(payload_key)
        if not payloads:
            print(C_ERROR + f"[ERROR] No default payload is available for {payload_key}.")
            return False

        config[payload_key] = payloads
        save_config(config)
        print(C_WARNING + f"[INFO] {payload_key} was empty. Added a demo payload to config.json.")
        if payload_key == "measurements_payload":
            print(C_WARNING + "[INFO] The full demo provisions the matching sensor in TiDB before sending.")

    body = {
        "version": "1.0",
        "request_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "device": {
            "id": config.get("device_id", "")
        },
        "action": action,
        "payloads": payloads
    }

    if not body["device"]["id"]:
        print(C_ERROR + "[ERROR] device_id is empty in config.json.")
        return False

    status, _ = run_request(
        title,
        "POST",
        "/api/sensor-data",
        headers=headers,
        body=body
    )
    return 200 <= status < 300


def cell_send_measurements():
    return send_sensor_data(
        "sensor.measurement",
        "Send Sensor Measurements (DMZ -> Worker -> TiDB)",
        "measurements_payload"
    )


def cell_send_alerts():
    return send_sensor_data(
        "sensor.alert",
        "Send Sensor Alerts (DMZ -> Worker -> TiDB)",
        "alerts_payload"
    )


def get_sensor_data(action, title):
    config = load_config()
    headers = get_user_headers()
    if headers is None:
        return

    if not config.get("gateway_id"):
        print(C_ERROR + "[ERROR] No gateway_id. Register a gateway first.")
        return

    body = {
        "version": "1.0",
        "action": action,
        "gateway_id": config["gateway_id"],
        "device": {
            "id": config.get("device_id", "")
        },
        "limit": config.get("limit", 50)
    }

    if not body["device"]["id"]:
        print(C_ERROR + "[ERROR] device_id is empty in config.json.")
        return

    status, _ = run_request(
        title,
        "POST",
        "/api/get-data",
        headers=headers,
        body=body
    )
    return 200 <= status < 300


def cell_get_measurements():
    return get_sensor_data(
        "sensor.measurement",
        "Read Measurements (Tkinter -> Worker -> TiDB)"
    )


def cell_get_alerts():
    return get_sensor_data(
        "sensor.alert",
        "Read Alerts (Tkinter -> Worker -> TiDB)"
    )


def show_config():
    try:
        config = load_config()
    except RuntimeError as error:
        print(C_ERROR + f"[ERROR] {error}")
        return

    display = dict(config)
    display["password"] = "********" if config.get("password") else "(empty)"
    display["user_token"] = mask_token(config.get("user_token", ""))
    display["hub_token"] = mask_token(config.get("hub_token", ""))

    print(f"\n{colorama.Style.BRIGHT}Current config.json:{C_RESET}")
    print(json.dumps(display, indent=4))


def run_full_demo():
    print(C_INFO + "[DEMO] Starting full MITM-CLI loop.")
    print(C_INFO + "[DEMO] The CLI provisions the demo device and sensors, sends sample data, then reads it back.")

    status, _ = run_request("Health Check", "GET", "/health")
    if status != 200:
        print(C_ERROR + "[STOPPED] Health check failed.")
        return

    if not cell_login_user():
        print(C_ERROR + "[STOPPED] User login failed.")
        return

    config = load_config()
    if not config.get("hub_token") or not config.get("gateway_id"):
        print(C_INFO + "[DEMO] No saved gateway found. Registering one now.")
        if not cell_register_gateway():
            print(C_ERROR + "[STOPPED] Gateway registration failed.")
            return
    else:
        print(C_INFO + "[INFO] Reusing the saved gateway. No new gateway will be created.")

    config = load_config()
    if not isinstance(config.get("alerts_payload"), dict) or not config["alerts_payload"]:
        config["alerts_payload"] = default_demo_payload("alerts_payload")
        save_config(config)
        print(C_WARNING + "[INFO] Added a sample warning alert to config.json.")

    print(C_INFO + "\n[DEMO] 1/5 - Provisioning the device and its sensors in TiDB.")
    if not cell_provision_demo_device():
        print(C_ERROR + "[STOPPED] Device provisioning failed. Check the Worker route and gateway ownership.")
        return

    print(C_INFO + "\n[DEMO] 2/5 - Sending a fake sensor measurement.")
    if not cell_send_measurements():
        print(C_ERROR + "[STOPPED] Measurement sending failed. Check the measurement payload and sensor units.")
        return

    print(C_INFO + "\n[DEMO] 3/5 - Sending a fake sensor alert.")
    if not cell_send_alerts():
        print(C_ERROR + "[STOPPED] Alert sending failed. Check that the device exists and is linked to this gateway.")
        return

    print(C_INFO + "\n[DEMO] 4/5 - Reading stored measurements back from TiDB.")
    if not cell_get_measurements():
        print(C_ERROR + "[STOPPED] Reading measurements failed.")
        return

    print(C_INFO + "\n[DEMO] 5/5 - Reading stored alerts back from TiDB.")
    if not cell_get_alerts():
        print(C_ERROR + "[STOPPED] Reading alerts failed.")
        return

    print(C_SUCCESS + "\n[DEMO] Full loop completed successfully.")
    print(C_SUCCESS + "[DEMO] Device and sensors were provisioned, data was sent to the Worker, stored, and read back.")

CELLS = {
    "2": ("Check server health", cell_health),
    "3": ("Register user", cell_register_user),
    "4": ("Login user", cell_login_user),
    "5": ("Register gateway", cell_register_gateway),
    "6": ("Send sensor measurements", cell_send_measurements),
    "7": ("Send sensor alerts", cell_send_alerts),
    "8": ("Retrieve measurements", cell_get_measurements),
    "9": ("Retrieve alerts", cell_get_alerts),
    "10": ("Provision demo device and sensors", cell_provision_demo_device)
}


def print_menu():
    try:
        config = load_config()
    except RuntimeError as error:
        print(C_ERROR + f"[ERROR] {error}")
        return

    print(f"\n{colorama.Style.BRIGHT}=== MITM-CLI ==={C_RESET}")
    print(f"Target: {C_INFO}{config.get('base_url', '')}{C_RESET} | Device: {C_INFO}{config.get('device_id', '')}{C_RESET}")
    print(f"Tokens: user={C_WARNING}{mask_token(config.get('user_token', ''))}{C_RESET} | hub={C_WARNING}{mask_token(config.get('hub_token', ''))}{C_RESET}\n")

    print(f"  [{C_USER}1{C_RESET}] Demonstrate the full loop")
    for key, (label, _) in CELLS.items():
        print(f"  [{C_USER}{key}{C_RESET}] {label}")
    print(f"  [{C_USER}c{C_RESET}] View config.json")
    print(f"  [{C_USER}0{C_RESET}] Exit")


def main():
    global interrupted

    try:
        load_config()
    except RuntimeError as error:
        print(C_ERROR + f"[ERROR] {error}")
        return

    while True:
        clear_terminal()
        print_banner()
        print_menu()

        try:
            choice = input(f"\n{C_USER}Select an option: {C_RESET}").strip().lower()
        except KeyboardInterrupt:
            print()
            continue
        except EOFError:
            print()
            break

        if choice == "0":
            break
        elif choice == "1":
            run_full_demo()
        elif choice == "c":
            show_config()
        elif choice in CELLS:
            CELLS[choice][1]()
        else:
            print(C_ERROR + "[ERROR] Unknown option.")

        if interrupted:
            interrupted = False
            continue

        try:
            input(f"\n{C_MUTED}Press Enter to continue...{C_RESET}")
        except KeyboardInterrupt:
            print()
            interrupted = False
            continue
        except EOFError:
            print()
            break


if __name__ == "__main__":
    main()