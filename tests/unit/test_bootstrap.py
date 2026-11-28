from pathlib import Path

import yaml


def test_project_config():
    root = Path(__file__).resolve().parents[2]
    config_path = root / "configs" / "config.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    assert config["project"]["name"] == "intelligent-credit-fraud-risk-platform"
    assert config["project"]["seed"] == 42
    assert config["paths"]["raw"] == "data/raw"
    assert config["paths"]["synthetic"] == "data/synthetic"
    assert config["paths"]["metrics"] == "outputs/metrics"