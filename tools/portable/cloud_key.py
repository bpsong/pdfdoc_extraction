"""Interactive LlamaCloud key setup for the portable Windows launcher."""

from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile


def _read_key(read_char: Callable[[], str]) -> str | None:
    """Read non-echoing Windows console input. None means cancel, empty means skip."""
    characters: list[str] = []
    columns = max(1, shutil.get_terminal_size().columns - 1)
    while True:
        count = len(characters)
        label = f"API key ({count} characters)  "
        mask = "*" * min(count, max(0, columns - len(label)))
        print("\r" + (label + mask).ljust(columns)[:columns], end="", flush=True)
        char = read_char()
        if char in ("\r", "\n", "\x1b", "\x03"):
            print()
            return None if char in ("\x1b", "\x03") else "".join(characters).strip()
        if char in ("\x00", "\xe0"):
            read_char()  # Consume the scan code for an arrow or function key.
        elif char == "\b":
            if characters:
                characters.pop()
        elif char == "\x15":  # Ctrl+U
            characters.clear()
        elif char == "\x16":
            # Some older consoles send a literal Ctrl+V instead of clipboard text.
            print("\nUse right-click to paste in this console.")
        elif char.isprintable():
            characters.append(char)


def _format_error(key: str) -> str | None:
    if key.count("llx-") > 1:
        return "Multiple keys detected. You may have pasted twice. Paste one key only."
    if not re.fullmatch(r"llx-[A-Za-z0-9_-]+", key):
        return "Enter a key starting with llx- without quotes or spaces."
    return None


def _check_access(key: str) -> str | None:
    """Check project access without uploading a document or exposing provider responses."""
    from llama_cloud import APIConnectionError, APIError, APIStatusError, LlamaCloud

    try:
        with LlamaCloud(api_key=key, timeout=12, max_retries=0) as client:
            client.v2_projects.list(page_size=1)
    except APIConnectionError:
        return "Cannot reach LlamaCloud. Check your internet connection and try again."
    except APIStatusError as exc:
        if exc.status_code == 401:
            return "LlamaCloud rejected the key. Check your API key and account region."
        if exc.status_code == 403:
            return "LlamaCloud denied project access. Check the key's permissions."
        if exc.status_code == 429:
            return "LlamaCloud is rate limiting requests. Please try again later."
        return f"LlamaCloud could not verify access (HTTP {exc.status_code})."
    except (APIError, OSError, ValueError):
        return "Could not verify LlamaCloud access. Check the service settings and try again."
    return None


def _save_key(path: Path, key: str) -> None:
    """Only replace the prior file after Windows has protected and written the key."""
    import win32crypt

    protected = win32crypt.CryptProtectData(key.encode(), "DocFlow", None, None, None, 1)
    stream = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(protected)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _prompt(path: Path, read_char: Callable[[], str]) -> str | None:
    """Give explicit feedback for each stage. Never print the input or exception text."""
    import pywintypes

    print("\nDocFlow - LlamaCloud setup")
    print("Paste once. Enter verifies and saves. Backspace edits. Ctrl+U clears. Esc cancels.")
    print("Leave blank and press Enter to " + ("keep the saved key." if path.exists() else "skip."))
    while True:
        key = _read_key(read_char)
        if not key:
            return key
        error = _format_error(key)
        if not error:
            print("Format OK. Checking LlamaCloud access...", flush=True)
            error = _check_access(key)
        if not error:
            print("LlamaCloud authentication successful.")
            try:
                _save_key(path, key)
            except (OSError, pywintypes.error):
                error = "Windows could not protect or save the key. Check folder permissions."
            else:
                print("API key encrypted and saved for this Windows account.")
                return key
        print(error)
        print("Saved key unchanged." if path.exists() else "No key was saved.")
        print("Press R to re-enter or C to cancel (no Enter needed).")
        while True:
            choice = read_char().lower()
            if choice == "r":
                break
            if choice in ("c", "\x1b", "\x03"):
                return None


def configure_cloud(folder: Path, replace: bool) -> bool:
    """Load the normal credential or prompt for a validated replacement."""
    import msvcrt
    import win32crypt

    saved = folder / "llamacloud.dpapi"
    inherited = os.environ.get("LLAMA_CLOUD_API_KEY", "").strip()
    if not replace and inherited:
        return True
    if replace or not saved.exists():
        if not sys.stdin.isatty():
            print("Open DocFlow in a Windows console to enter your API key.")
            return False
        entered = _prompt(saved, msvcrt.getwch)
        if entered is None:
            print("Setup cancelled.")
            return False
        if entered:
            os.environ["LLAMA_CLOUD_API_KEY"] = entered
            if inherited:
                print("An environment key will take priority on the next ordinary launch.")
            return True
        if inherited or not saved.exists():
            return True
    raw = win32crypt.CryptUnprotectData(saved.read_bytes(), None, None, None, 1)[1]
    os.environ["LLAMA_CLOUD_API_KEY"] = raw.decode()
    return True
