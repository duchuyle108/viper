import random
import time
import os

from fastapi import FastAPI

from app.core.config import LOG_LEVEL
from app.mgmt.provider import AttackerMgmtProvider
from app.utils.logging import build_logger
from common.logging import get_default_log_file_path
from common.mgmt_api import MgmtApiConfig, create_mgmt_router

random.seed(time.time_ns())

app = FastAPI(title="ViPER Attacker")

os.environ.setdefault("MGMT_API_LOG_FILE_PATH", get_default_log_file_path("viper.attacker"))
mgmt_config = MgmtApiConfig.from_env()
logger = build_logger(
    name="viper.attacker",
    log_file_path=mgmt_config.log_file_path,
    log_level=LOG_LEVEL,
)
logger.info("attacker service starting")
app.include_router(create_mgmt_router(provider=AttackerMgmtProvider(), config=mgmt_config))
