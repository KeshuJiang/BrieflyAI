"""Tests for config loading."""
import os
import tempfile

import pytest
import yaml

from brieflyai.config import load_config


def _write_config(data: dict) -> str:
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False)
    yaml.dump(data, f)
    f.close()
    return f.name


class TestLoadConfig:
    def test_loads_yaml_file(self):
        path = _write_config({"email": {"recipients": ["a@example.com"]}, "bedrock": {"region": "us-east-1"}})
        config = load_config(path)
        assert config["email"]["recipients"] == ["a@example.com"]
        assert config["bedrock"]["region"] == "us-east-1"

    def test_injects_gmail_password_from_env(self, monkeypatch):
        monkeypatch.setenv("GMAIL_APP_PASSWORD", "secret-pw")
        path = _write_config({"email": {"recipients": []}})
        config = load_config(path)
        assert config["email"]["password"] == "secret-pw"

    def test_password_empty_when_env_not_set(self, monkeypatch):
        monkeypatch.delenv("GMAIL_APP_PASSWORD", raising=False)
        path = _write_config({"email": {"recipients": []}})
        config = load_config(path)
        assert config["email"]["password"] == ""

    def test_raises_on_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/path/config.yaml")
