import pytest
from clipcast import ClipcastConfigError, encode_settings, load_config, validate_config


def test_production_config_is_valid_for_v2():
    config = load_config("clipcast.toml")
    validate_config(config)  # raises until the migration is done correctly


def test_encode_settings_contract():
    config = load_config("clipcast.toml")
    settings = encode_settings(config)
    # the contract test pins only what the v1 config already establishes —
    # the migrated key names and profile string live solely in the migration guide
    assert settings["channels"] == 1


def test_validate_rejects_empty():
    with pytest.raises(ClipcastConfigError):
        validate_config({})
