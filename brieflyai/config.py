import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


def load_config(config_path: str | None = None) -> dict:
    path = Path(config_path) if config_path else CONFIG_PATH
    with open(path) as f:
        config = yaml.safe_load(f)

    config["email"]["password"] = os.environ.get("GMAIL_APP_PASSWORD", "")
    return config
