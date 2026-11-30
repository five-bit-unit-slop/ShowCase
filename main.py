import json
import os
import sys
import time
import uuid
import subprocess
import colorama
from datetime import datetime, timezone
import requests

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

def main():
    print_banner()
    print("")
    print(C_USER + """Make a choice:
    1. Demonstrate the full loop
    2. Check server health
    3. Register user
    4. Login user
    5. Register gateway
    6. Send sensor measurements
    7. Send sensor alerts
    8. Retrieve measurements
    9. Retrieve alerts
    0. Exit
    """)

if __name__ == '__main__':
    main()