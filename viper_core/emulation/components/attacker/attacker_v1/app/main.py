import random
import time

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import API_HOST, API_PORT, RANDOM_SEED

if RANDOM_SEED is None:
    random.seed(time.time_ns())
else:
    random.seed(RANDOM_SEED)

app = FastAPI(title="ViPER Attacker")

app.include_router(router)
