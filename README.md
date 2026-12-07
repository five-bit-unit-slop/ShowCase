```md
▐██  ▐██▐██▐██████▐██  ▐██       ▐██████▐██   ▐██
▐███▐███▐██  ▐██  ▐███▐███       ▐██    ▐██   ▐██
▐██▐█▐██▐██  ▐██  ▐██▐█▐██▐██████▐██    ▐██   ▐██
▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██    ▐██   ▐██
▐██  ▐██▐██  ▐██  ▐██  ▐██       ▐██████▐█████▐██
```
*Small utility to demonstrate the capabilities of MITM Server.*

## Usage

pip install requests colorama
python main.py

Run `python main.py --help` for all commands. Interactive menu by default.

Run options (`--config`, `--base-url`, `--device-id`, `--gateway-id`,
`--activation-code`, `--export`, `--timeout`, `-y`, `--color`) work before or
after the command, so both of these are valid:

python main.py --export out read-all
python main.py read-all --export out -y

### Commands

| Command | Description |
|---|---|
| `demo` | Full loop: health, login, gateway, send, read back |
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
| `get-measurements` | Read measurements `POST /api/get-data` (all configured devices) |
| `get-alerts` | Read alerts `POST /api/get-data` (all configured devices) |
| `read-all` | Read measurements + alerts for all configured devices |
| `config` | Show effective config (secrets masked) |

### Config

Copy `config.example.json` to `config.json` and fill in:

- `username`, `password` for login and register
- `activation_code` required for `register` only, format `XXXX-XXXX-XXXX`
- `device_id` must already exist in TiDB (no device-creation endpoint yet)
- `device_ids` extra devices to read alongside `device_id` (multi-device reads)
- `limit` 1 to 100 for `get-data`
- `export_dir` if set, read responses are saved as `{device}_{measurements|alerts}.json` (or use `--export DIR`)

Or use env vars: `MITM_USERNAME`, `MITM_PASSWORD`, `MITM_ACTIVATION_CODE`, etc.

> Note: `/api/get-data` only returns the latest 100 rows per device, there is no
> pagination or "all devices" query on the server. `read-all` fetches
> measurements + alerts for every device in `device_id` + `device_ids`.

## AI

Made mainly using AI as its only meant to demonstrate MITM, not to be used in final end product.
