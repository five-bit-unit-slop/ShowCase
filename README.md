```text
▐██  ▐██▐██▐██████▐██  ▐██       ▐██████▐██   ▐██
▐███▐███▐██  ▐██  ▐███▐███       ▐██    ▐██   ▐██
▐██▐█▐██▐██  ▐██  ▐██▐█▐██▐██████▐██    ▐██   ▐██
▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██    ▐██   ▐██
▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██████▐█████▐██
```

*Small utility to demonstrate the capabilities of MITM Server.*

## Usage

```bash
pip install requests colorama
python main.py
```

Run `python main.py --help` for all commands. Interactive menu by default.

### Commands

| Command | Description |
|---|---|
| `demo` | Full loop: health → login → gateway → send → read back |
| `health` | Liveness check `GET /health/live` (no auth) |
| `health-full` | Full DB check `GET /health` (requires token) |
| `register` | Register user `POST /auth/register` (requires `activation_code`) |
| `login` | Login `POST /auth/login/user`, saves user token |
| `gateway` | Register gateway `POST /auth/login/hub`, saves hub token |
| `gateways` | List gateways `POST /auth/gateway/list` |
| `gateway-revoke` | Revoke gateway `POST /auth/gateway/revoke` |
| `gateway-rotate` | Rotate hub token `POST /auth/gateway/rotate` |
| `send-measurements` | Send measurements `POST /api/sensor-data` |
| `send-alerts` | Send alerts `POST /api/sensor-data` |
| `get-measurements` | Read measurements `POST /api/get-data` |
| `get-alerts` | Read alerts `POST /api/get-data` |
| `config` | Show effective config (secrets masked) |

### Config

Copy `config.example.json` to `config.json` and fill in:

- `username`, `password` — for login/register
- `activation_code` — required for `register` only, format `XXXX-XXXX-XXXX`
- `device_id` — must already exist in TiDB (no device-creation endpoint yet)
- `limit` — 1–100 for `get-data`

Or use env vars: `MITM_USERNAME`, `MITM_PASSWORD`, `MITM_ACTIVATION_CODE`, etc.

## AI

Made mainly using AI as its only meant to demonstrate MITM, not to be used in final end product.
