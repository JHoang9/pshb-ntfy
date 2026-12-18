import logging

from src import create_app, Database
from src.config import load


log = logging.getLogger(__name__)

config = load()
logging.basicConfig(
    level=config.log_level,
    format="%(asctime)s %(levelname)s: %(message)s",
    filename=config.server_log_file
)

if not config.log_webserver:
    logging.getLogger("uvicorn").disabled = True
    logging.getLogger("uvicorn.error").disabled = True
    logging.getLogger("uvicorn.access").disabled = True

db = Database(config.database_filepath)
app = create_app(config)
