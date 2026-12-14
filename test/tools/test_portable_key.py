"""Check the portable key prompt with synthetic input and no network traffic."""

import os
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from llama_cloud import APIConnectionError, APIStatusError

from tools.portable import cloud_key


def test_masking_count_edit_clear_and_cancel(capsys: pytest.CaptureFixture[str]) -> None:
    entered = "llx-synthetic"
    read = iter("\breset\x15" + entered + "X\b\xe0K\r").__next__
    assert cloud_key._read_key(read) == entered
    output = capsys.readouterr().out
    assert f"({len(entered)} characters)" in output
    assert "*" * len(entered) in output
    assert "reset" not in output and entered not in output
    assert cloud_key._read_key(iter("\x1b").__next__) is None
    assert cloud_key._read_key(iter("\r").__next__) == ""


@pytest.mark.parametrize("status, expected", [
    (401, "rejected"), (403, "permissions"), (429, "rate limiting"),
    (503, "HTTP 503"), (None, "internet connection"),
])
def test_access_check_returns_safe_guidance(status: int | None, expected: str) -> None:
    request = httpx.Request("GET", "https://example.invalid")
    private = "synthetic confidential response"
    error = (
        APIStatusError(private, response=httpx.Response(status, request=request), body=private)
        if status else APIConnectionError(message=private, request=request)
    )
    with patch("llama_cloud.LlamaCloud") as sdk:
        check = sdk.return_value.__enter__.return_value.v2_projects.list
        check.side_effect = error
        message = cloud_key._check_access("llx-synthetic")
        assert message and expected in message and private not in message
        check.assert_called_once_with(page_size=1)


@pytest.mark.skipif(os.name != "nt", reason="Windows console and credential storage")
class TestWindowsKeyPrompt:
    def test_repeated_paste_and_malformed_key_retry_before_saving(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str],
    ) -> None:
        saved = tmp_path / "llamacloud.dpapi"
        key = "llx-synthetic"
        read = iter(key * 2 + "\rrbad input\rR" + key + "\r").__next__
        with patch("tools.portable.cloud_key._check_access", return_value=None) as verify:
            assert cloud_key._prompt(saved, read) == key
            verify.assert_called_once_with(key)
        output = capsys.readouterr().out
        assert "pasted twice" in output and "without quotes" in output
        assert "authentication successful" in output and "encrypted and saved" in output
        assert key not in output and key.encode() not in saved.read_bytes()

    @pytest.mark.parametrize("keys", ["\x1b", "llx-synthetic\rc", "llx-synthetic\r\x1b"])
    def test_abort_preserves_key_and_environment(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keys: str,
    ) -> None:
        saved = tmp_path / "llamacloud.dpapi"
        saved.write_bytes(b"previous")
        monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "inherited")
        with (
            patch("sys.stdin.isatty", return_value=True), patch("msvcrt.getwch", side_effect=keys),
            patch("tools.portable.cloud_key._check_access", return_value="Rejected"),
        ):
            assert not cloud_key.configure_cloud(tmp_path, True)
        assert os.environ["LLAMA_CLOUD_API_KEY"] == "inherited"
        assert saved.read_bytes() == b"previous"

    def test_failed_replace_leaves_saved_file_intact(self, tmp_path: Path) -> None:
        saved = tmp_path / "llamacloud.dpapi"
        saved.write_bytes(b"previous")
        with (
            patch("tools.portable.cloud_key._check_access", return_value=None),
            patch.object(Path, "replace", side_effect=PermissionError),
        ):
            assert cloud_key._prompt(saved, iter("llx-synthetic\rc").__next__) is None
        assert list(tmp_path.iterdir()) == [saved]
        assert saved.read_bytes() == b"previous"

    def test_empty_input_keeps_previous_key_without_checking_again(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("LLAMA_CLOUD_API_KEY", raising=False)
        saved = tmp_path / "llamacloud.dpapi"
        cloud_key._save_key(saved, "llx-synthetic")
        encrypted = saved.read_bytes()
        with (
            patch("sys.stdin.isatty", return_value=True), patch("msvcrt.getwch", return_value="\r"),
            patch("tools.portable.cloud_key._check_access") as verify,
        ):
            assert cloud_key.configure_cloud(tmp_path, True)
            verify.assert_not_called()
        assert saved.read_bytes() == encrypted
        assert os.environ["LLAMA_CLOUD_API_KEY"] == "llx-synthetic"
