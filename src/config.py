from dataclasses import dataclass
from pathlib import Path
import tomllib
from dotenv import load_dotenv
from logging import INFO, DEBUG, WARNING, ERROR, CRITICAL

@dataclass(frozen=True)
class Config:
    log_level: str
    log_webserver: bool
    server_log_file: str
    script_log_file: str
    database_filepath: Path
    channel_dir: Path
    default_lease: int
    cron: bool
    cronjob: str
    cronjob_comment: str
    refresh_interval: int
    log_topic: str
    feed_topic: str
    thumbnail: bool
    thumbnail_quality: str

def load(path: str = "config.toml") -> Config:
    if not isinstance(path, str):
        raise TypeError("Filepath not a string")
    root_path = Path(__file__).resolve().parent.parent
    config_file = Path(root_path / path)

    if config_file.suffix.lower() != ".toml":
        raise ValueError("Invalid filetype. Only TOML files supported")

    with config_file.open("rb") as f:
        data = tomllib.load(f)

    if not load_dotenv(root_path / ".env"):
        raise FileNotFoundError(".env file missing")

    db_dir = Path(data["database"]["filepath"])
    db_dir.parent.mkdir(parents=True, exist_ok=True)
    channel_dir = Path(data["script"]["channel_dir"])
    channel_dir.mkdir(parents=True, exist_ok=True)

    return Config(
        log_level=data["debug"]["log_level"],
        log_webserver=data["debug"]["log_webserver"],
        server_log_file=data["debug"]["server_log_file"],
        script_log_file=data["debug"]["script_log_file"],
        database_filepath=db_dir,
        channel_dir=channel_dir,
        default_lease=data["script"]["default_lease"],
        cron=data["script"]["cron"]["enabled"],
        cronjob=data["script"]["cron"]["cronjob_command"],
        cronjob_comment=data["script"]["cron"]["cronjob_comment"],
        refresh_interval=data["script"]["cron"]["refresh_hour_interval"],
        log_topic=data["ntfy"]["log_topic"],
        feed_topic=data["ntfy"]["feed_topic"],
        thumbnail=data["ntfy"]["youtube"]["thumbnail"],
        thumbnail_quality=data["ntfy"]["youtube"]["thumbnail_quality"]
    )
