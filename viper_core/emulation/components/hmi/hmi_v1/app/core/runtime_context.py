import os

from app.core.config import get_component_name, get_log_level
from common.logging import configure_component_logging, get_default_log_file_path
from common.mgmt_api import MgmtApiConfig

component_name = get_component_name()
os.environ.setdefault("MGMT_API_LOG_FILE_PATH", get_default_log_file_path(component_name))
mgmt_config = MgmtApiConfig.from_env()
logger = configure_component_logging(
    component_name=component_name,
    log_file_path=mgmt_config.log_file_path,
    log_level=get_log_level(),
)
