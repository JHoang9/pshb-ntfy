# PubSubHubbub to ntfy

A FastAPI service that maintains PubSubHubbub subscriptions for YouTube channels and forwards new videos to an [ntfy](https://ntfy.sh/) topic.

- [How it Works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the service](#running-the-service)
- [Maintaining subscriptions](#maintaining-subscriptions)
- [Known issues](#known-issues)
- [License](#license)

## How it works

1. `check_subs.py` registers YouTube channel subscription with PubSubHubbub.
2. PubSubHubbub verifies and notifies the public callback URL.
3. The FastAPI server receives feed updates and publishes notifications to ntfy.
4. The script periodically checks subscription expiration dates and renews subscriptions that are close to expiring.

## Requirements

- Python 3.11 or newer
- A publicly accessible HTTPS URL for the FastAPI callback
- An ntfy server or topic

## Installation

Create and activate a virtual environment, then install the dependencies:

**Linux/macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows**

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Configuration

### Environment variables

Copy the example file and set both values:

```bash
cp .env.example .env
```

```dotenv
CALLBACK_URL="https://pshb.example.com"
NTFY_URL="https://ntfy.example.com/"
```

- `CALLBACK_URL` must be the public base URL for this server. It must be reachable by PubSubHubbub.
- `NTFY_URL` must be the base URL of your ntfy server and should end with `/`.

### Application settings

Copy the example configuration and edit `config.toml`:

```bash
cp config.toml.example config.toml
```
Key settings include:

| Setting | Purpose |
| --- | --- |
| `database.filepath` | SQLite database location |
| `script.channel_dir` | Directory containing channel JSON files |
| `script.default_lease` | Initial PubSubHubbub lease duration in seconds |
| `script.cron.python_exec_path` | Absolute path to the Python executable used by cron |
| `script.cron.refresh_hour_interval` | Number of hours between refresh checks |
| `ntfy.log_topic` | Topic for subscription log messages |
| `ntfy.feed_topic` | Topic for YouTube feed notifications |
| `ntfy.youtube.thumbnail` | Whether to attach video thumbnails |

For cron, set `python_exec_path` to the virtual environment's Python executable.

### Channel subscriptions

Create a JSON file in the directory configured by `script.channel_dir`. Each entry needs a YouTube channel ID and a display name:

```json
[
  {
    "id": "UCJa14zeVf8p6clixTOIOVyQ",
    "name": "jake"
  }
]
```

Channel IDs are the values beginning with `UC` in YouTube channel URLs. Add or edit files and rerun `check_subs.py` to process changes. Note that a file will not be checked if it has the same hash as its previous read.

## Running the service
To start the FastAPI server:

```bash
fastapi run main.py --host 0.0.0.0 --port 8000
```

Checking the health of the server is available at `http://localhost:8000/health`. A production deployment should run behind an HTTPS reverse proxy and configure `CALLBACK_URL` to use the public URL.

For development with automatic reload:

```bash
fastapi dev main.py
```

## Maintaining Subscriptions

Sending new and or renewing subscriptions is done through the accompanying script. The script can be run from the project directory:

```bash
# Linux/macOS
python3 check_subs.py

# Windows
python check_subs.py
```

The script sends new or renewed subscriptions to PubSubHubbub. On Linux, it also creates a user cron job if one is not already present. The cron schedule is controlled by `refresh_hour_interval`.

> [!IMPORTANT]
> Windows does not natively use the cron integration. Scheduling a run of `check_subs.py` with Task Scheduler or another process scheduler for automatic renewing of subscriptions.

## Known issues

- Feed posts may be repeated for the same video.

## License

This project is licensed under the GPL-3.0 license.
