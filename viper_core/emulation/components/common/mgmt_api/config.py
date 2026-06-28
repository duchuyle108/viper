import os
from dataclasses import dataclass


@dataclass(frozen=True)
class MgmtApiConfig:
    host: str = "0.0.0.0"
    port: int = 9999
    enable_command_exec: bool = True
    default_command_timeout_s: int = 10
    max_command_timeout_s: int = 60
    log_file_path: str = "/viper_tmp/viper.log"
    default_log_lines: int = 200
    max_log_lines: int = 5000

    @staticmethod
    def from_env() -> "MgmtApiConfig":
        return MgmtApiConfig(
            host=os.getenv("MGMT_API_HOST", "0.0.0.0"),
            port=int(os.getenv("MGMT_API_PORT", "9999")),
            enable_command_exec=os.getenv("MGMT_API_ENABLE_COMMAND_EXEC", "1") not in {"0", "false", "False"},
            default_command_timeout_s=int(os.getenv("MGMT_API_DEFAULT_COMMAND_TIMEOUT_S", "10")),
            max_command_timeout_s=int(os.getenv("MGMT_API_MAX_COMMAND_TIMEOUT_S", "60")),
            log_file_path=os.getenv("MGMT_API_LOG_FILE_PATH", "/viper_tmp/viper.log"),
            default_log_lines=int(os.getenv("MGMT_API_DEFAULT_LOG_LINES", "200")),
            max_log_lines=int(os.getenv("MGMT_API_MAX_LOG_LINES", "5000")),
        )
