from pathlib import Path


class EmulationConstants:
    DEFAULT_REPO_ROOT = Path(".")
    DEFAULT_RUN_PATH = Path("viper_runs/emulations")

    SCENARIOS_DIR = Path("scenarios")
    SCENARIO_TEMPLATE_DIR = Path("emulation_templates")
    SCENARIO_DIR_PREFIX = "s"
    SCENARIO_YAML_FILENAME = "scenario.yaml"

    RENDERED_DIRNAME = "rendered"
    LOGS_DIRNAME = "logs"
    DATA_DIRNAME = "data"

    RENDERED_DEPLOY_SH = "deploy.sh"
    RENDERED_DESTROY_SH = "destroy.sh"

    META_YAML_FILENAME = "meta.yaml"