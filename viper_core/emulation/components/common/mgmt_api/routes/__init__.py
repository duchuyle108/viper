from .agent import create_agent_router
from .config import create_config_router
from .control import create_control_router
from .debug import create_debug_router
from .info import create_info_router
from .network import create_network_router

__all__ = [
    "create_agent_router",
    "create_config_router",
    "create_control_router",
    "create_debug_router",
    "create_info_router",
    "create_network_router",
]
