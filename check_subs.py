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
    filename=config.script_log
)
def subscribe(channel_id, lease_seconds):
    data = "&".join([
        f"hub.topic=https://www.youtube.com/xml/feeds/videos.xml?channel_id={channel_id}",
        "hub.mode=subscribe",
        f"hub.callback={os.getenv("CALLBACK_URL")}",
        f"hub.lease_seconds={lease_seconds}"
    ])
    requests.post("https://pubsubhubbub.appspot.com/subscribe", data=data)
    log.info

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
            log.info(f"Unfamiliar hash, reading: {filename}")
            with file_obj.open("r") as f:
                file_data = json.load(f)
            for data in file_data:
                channel_id = data["id"]
                name = data["name"]
                db.add_channel(channel_id, name)
                random_day_offset = random.randint(-3,4) * 60 * 60 * 24
                lease = config.default_lease + random_day_offset
                subscribe(channel_id, lease)
                log.info(f"Subscribe request sent for {name} for {lease} seconds")
                time.sleep(random.randint(1,10)/10)
            db.update_file_hash(filename, current_sha256)
        else:
            log.info(f"Familiar hash, not reading: {filename}")
    upcoming = db.upcoming_expires()
    if upcoming:
        log.info(f"{len(upcoming)} upcoming channel expirations. Resubscribing...")
        for channel_id in upcoming:
            random_day_offset = random.randint(-3,4) * 60 * 60 * 24
            lease = config.default_lease + random_day_offset
            subscribe(channel_id, lease)
            log.info(f"Resubscribe request sent for {name} for {lease} seconds")
    else:
        log.info("No upcoming expires")

cron = CronTab(user=True)
if not list(cron.find_comment("PubSubHubbub Subscription Script")):
    job = cron.new(command=f"{config.python_path} {Path(__file__).resolve()}", 
                comment="PubSubHubbub Subscription Script")
    job.hour.every(config.refresh_interval)
    cron.write()
    log.info(f"Cronjob not found, writing new job. Refreshes every {config.refresh_interval}")
else:
    log.info("Existing cronjob of same comment. Not writing another...")