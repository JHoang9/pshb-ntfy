from dataclasses import dataclass
from pathlib import Path
import tomllib
from dotenv import load_dotenv
from logging import INFO, DEBUG, WARNING, ERROR, CRITICAL

@dataclass(frozen=True)
class Config:
    database_filepath: Path
    channel_dir: Path
    default_lease: int
    python_path: str
    refresh_interval: int
    log_topic: str
    feed_topic: str
    thumbnail: bool
    thumbnail_quality: str
    log_level: str
    server_log: str
    script_log: str

def load(path: str = "config.toml") -> Config:
    root_path = Path(__file__).resolve().parent.parent
    load_dotenv(root_path / ".env")
    with Path(root_path / path).open("rb") as f:
        data = tomllib.load(f)
    
    return Config(
        database_filepath=data["database"]["filepath"],
        channel_dir=data["script"]["channel_dir"],
        default_lease=data["script"]["default_lease"],
        python_path=data["script"]["cron"]["python_exec_path"],
        refresh_interval=data["script"]["cron"]["refresh_hour_interval"],
        log_topic=data["ntfy"]["log_topic"],
        feed_topic=data["ntfy"]["feed_topic"],
        thumbnail=data["ntfy"]["youtube"]["thumbnail"],
        thumbnail_quality=data["ntfy"]["youtube"]["thumbnail_quality"],
        log_level=data["debug"]["log_level"].uppercase(),
        server_log=data["debug"]["server_log"],
        script_log=data["debug"]["script_log"]
    )