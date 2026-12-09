from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
import datetime
import feedparser
from asyncio import to_thread
import requests
import logging
import os
import time
from collections import deque

from .database import Database
from .config import Config

log = logging.getLogger(__name__)

cache = deque(maxlen=15)

def create_app(config: Config) -> FastAPI:
    """
    Returns FastAPI app that when given a get request at '/', will look for 'hub.challenge' and return given challenge.
    If a post request to '/' request's query_params include a 'hub.mode', will save given 'hub.topic's last 24 
    characters as channel_id and calculate when given topic's subscriptions should expire and save both into Database 
    with filepath specified in config.toml. App also includes a health check accessible at '/health'.
    """
    app = FastAPI()

    @app.get("/")
    def get_subscription(request: Request):
        mode = request.query_params.get("hub.mode")
        challenge = request.query_params.get("hub.challenge")

        if challenge:
            log.debug(f"GET request with {challenge} received")
            if mode == "subscribe":
                lease_seconds = int(request.query_params.get("hub.lease_seconds"))
                topic = request.query_params.get("hub.topic")
                channel_id = topic[-24:]
                expires_in = datetime.datetime.now() + datetime.timedelta(seconds=lease_seconds)
                log.debug(f"Request has {lease_seconds} lease seconds for channel id: {channel_id}")

                with Database(config.database_filepath) as db:
                    db.update_channel(channel_id, expires_in)
                requests.post(f"{os.getenv("NTFY_URL")}{config.log_topic}", 
                            data=f"Subscribed to {channel_id}")
                
            return PlainTextResponse(content=challenge, status_code=200)
        body = request.body()
        log.error(f"GET request wit no challenge: {body}")
        return PlainTextResponse(content="Missing hub.challenge", status_code=400)

    @app.post("/")
    async def topic_post(request: Request):
        body = await request.body()
        entry = feedparser.parse(body).entries[0]
        video_id = entry["yt_videoid"]
        if not video_id in cache:
            authors = ", ".join([author['name'] for author in entry.authors])
            message = f"{authors} - {entry.title}"
            thumbnail = {}
            if config.thumbnail:
                thumbnail = {"Atttach": f"https://img.youtube.com/vi/{entry.yt_videoid}/{config.thumbnail_quality}.jpg"}
            feed_url = f"{os.getenv("NTFY_URL")}{config.feed_topic}"
            log.debug(f"POSTing {message} to {feed_url}")
            response = await to_thread(requests.post, feed_url, data=message, headers=thumbnail)
            cache.append(video_id)
            return response.status_code

    @app.get("/health")
    def health():
        return {"status": "healhty"}

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = time.perf_counter()
        response = await call_next(request)
        total_time = time.perf_counter() - start_time
        log.debug(f"{request.method} {request.url.path} {response.status_code} {total_time:.3f}s")
        return response

    return app