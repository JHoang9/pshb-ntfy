import requests
import hashlib
import random
import os
import time
import json
from crontab import CronTab
from pathlib import Path
import logging

from src import Database
from src.config import load

log = logging.getLogger(__name__)
config = load()
logging.basicConfig(
    level=config.log_level,
    format="%(asctime)s %(levelname)s: %(message)s",
    filename=config.script_log_file
)

def _post(mode, channel_id, lease_seconds: int = 0):
    data = "&".join([
        f"hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id={channel_id}",
        f"hub.mode={mode}",
        f"hub.callback={os.getenv("CALLBACK_URL")}",
        f"hub.lease_seconds={lease_seconds}" if lease_seconds != 0 else ""
    ])
    requests.post("https://pubsubhubbub.appspot.com/subscribe", data=data)
    log.info("Sent %s request for %s", mode, channel_id)

def subscribe(channel_id, lease_seconds):
    _post("subscribe", channel_id, lease_seconds)

def unsubscribe(channel_id):
    _post("unsubscribe", channel_id)

def get_sha256(filepath: Path):
    with filepath.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256")
    return digest.hexdigest()

server_health = requests.get(f"{os.getenv("CALLBACK_URL")}/health")
if server_health.status_code == 200:
    log.info("Server healthy")
    db = Database(config.database_filepath)
    for file_obj in [f for f in Path(config.channel_dir).iterdir() if f.is_file()]:
        filename = file_obj.name
        sha256 = db.check_file_hash(filename)
        current_sha256 = get_sha256(file_obj)
        if current_sha256 != sha256:
            log.info("Unfamiliar hash, reading: %s", filename)
            with file_obj.open("r") as f:
                file_data = json.load(f)
            associated_channels = db.get_file_channels(filename)
            for data in file_data:
                channel_id = data["id"]
                name = data["name"]
                if channel_id not in associated_channels:
                    db.add_channel(channel_id, name, filename)
                    random_day_offset = random.randint(-3,4) * 60 * 60 * 24
                    lease = config.default_lease + random_day_offset
                    subscribe(channel_id, lease)
                    log.info("Subscribe request sent for %s for %ss", name, lease)
                    time.sleep(random.randint(1,10)/10)
                else:
                    associated_channels.remove(channel_id)
            for missing_id in associated_channels:
                unsubscribe(missing_id)
            db.update_file_hash(filename, current_sha256)
        else:
            log.info("Familiar hash, not reading: %s", filename)
    upcoming = db.upcoming_expires(get_name=True)
    if upcoming:
        log.info("%s upcoming channel expirations. Resubscribing...", len(upcoming))
        for channel in upcoming:
            channel_id, name = channel
            random_day_offset = random.randint(-3,4) * 60 * 60 * 24
            lease = config.default_lease + random_day_offset
            subscribe(channel_id, lease)
            log.info("Resubscribe request sent for %s for %ss", name, lease)
    else:
        log.info("No upcoming expires")

if config.cron:
    cron = CronTab(user=True)
    if not list(cron.find_comment(config.cronjob_comment)):
        job = cron.new(command=config.cronjob, comment=config.cronjob_comment)
        job.hour.every(config.refresh_interval)
        cron.write()
        log.info("Cronjob not found, writing new job. Refreshes every %s", config.refresh_interval)
    else:
        log.info("Existing cronjob of same comment. Not writing another...")
