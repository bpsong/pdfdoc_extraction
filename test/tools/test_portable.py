"""Test isolated first-run provisioning without live requests."""

import os
from pathlib import Path
from unittest.mock import patch

import bcrypt
import pytest
import yaml

from modules.config_manager import ConfigManager, ConfigurationError
from modules.db.connection import managed_connect
from modules.db.repositories import UserRepository
from modules.services.ingress_binding_service import IngressBindingService
from modules.services.pipeline_definition_service import PipelineDefinitionService
from tools.config_check.stored_validator import StoredSourceValidator
from tools.portable.cloud_key import configure_cloud
from tools.portable.launch import ALIAS, new_settings, setup


@pytest.mark.skipif(os.name != "nt", reason="Windows credential protection")
def test_portable_key_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLAMA_CLOUD_API_KEY", raising=False)
    with (
        patch("sys.stdin.isatty", return_value=True),
        patch("msvcrt.getwch", side_effect="llx-synthetic-placeholder\r"),
        patch("tools.portable.cloud_key._check_access", return_value=None),
    ):
        assert configure_cloud(tmp_path, False)
    assert b"synthetic-placeholder" not in (tmp_path / "llamacloud.dpapi").read_bytes()
    monkeypatch.delenv("LLAMA_CLOUD_API_KEY")
    assert configure_cloud(tmp_path, False)
    assert os.environ["LLAMA_CLOUD_API_KEY"] == "llx-synthetic-placeholder"


def test_portable_startup_and_restart(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "synthetic-placeholder")
    with patch("builtins.input", return_value=""), patch("builtins.print") as messages:
        config = setup(tmp_path)
        password = next(call.args[0].split(" ", 1)[1] for call in messages.call_args_list
                        if call.args[0].startswith("Password: "))
    with patch("builtins.input", side_effect=AssertionError("Unexpected repeat setup")):
        restarted = setup(tmp_path)
    assert restarted.get("web.secret_key") == config.get("web.secret_key")
    with managed_connect(restarted) as conn:
        settings = yaml.safe_load((tmp_path / "config.yaml").read_text(encoding="utf-8"))
        assert StoredSourceValidator(conn, runtime_config=settings).validate_default().is_valid
        admin = UserRepository(conn).get("admin")
        assert admin and bcrypt.checkpw(password.encode(), admin["password_hash"].encode())
        binding, = IngressBindingService(conn, restarted).list()
        assert not binding["enabled"]
        version = PipelineDefinitionService(conn, restarted).load_version(binding["pipeline_version_id"])
        assert list(version.pipeline) == ["llamacloud_split", "extract_pdf", "store_metadata_as_json"]
        assert Path(binding["folder_path"]) == tmp_path / "watch"
    for path in (tmp_path / "config.yaml", tmp_path / "app_state.sqlite3"):
        content = path.read_bytes()
        if password.encode() in content or b"synthetic-placeholder" in content:
            pytest.fail("A credential was persisted in clear text")


def test_portable_interrupted_setup_retries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLAMA_CLOUD_API_KEY", raising=False)
    with patch("builtins.input", side_effect=EOFError), patch("builtins.print"), pytest.raises(EOFError):
        setup(tmp_path)
    assert not (tmp_path / "app_state.sqlite3").exists()
    with patch("builtins.input", return_value=""), patch("builtins.print"):
        config = setup(tmp_path)
    with managed_connect(config) as conn:
        assert not IngressBindingService(conn, config).list()
        assert conn.execute("SELECT count(*) FROM pipeline_drafts").fetchone()[0] == 1


def test_environment_key_is_opt_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "synthetic-placeholder")
    settings = new_settings(tmp_path, 8765)
    for folder in ("watch", "uploads"):
        (tmp_path / folder).mkdir()
    config_path = tmp_path / "config.yaml"
    settings.pop("use_llamacloud_environment")
    config_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    assert ALIAS not in ConfigManager(config_path).get("pipeline_secrets", {})
    settings["use_llamacloud_environment"] = True
    settings["pipeline_secrets"] = {ALIAS: "explicit"}
    config_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    assert ConfigManager(config_path).get("pipeline_secrets")[ALIAS] == "explicit"
    settings["pipeline_secrets"] = None
    config_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    assert ConfigManager(config_path).get("pipeline_secrets")[ALIAS] == "synthetic-placeholder"
    settings["pipeline_secrets"] = []
    config_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Invalid pipeline secret aliases"):
        ConfigManager(config_path)
