"""Review lease limits shared by settings validation and claim creation."""

from typing import Any

DEFAULT_LOCK_MINUTES = 60
# Even an unattended review should be recoverable within a year. This also
# keeps user-supplied intervals well inside datetime's representable range.
MAX_LOCK_MINUTES = 365 * 24 * 60


def valid_lock_minutes(value: Any) -> bool:
    """Accept whole minutes, including existing decimal strings in YAML."""
    if isinstance(value, str):
        try:
            value = int(value)
        except ValueError:
            return False
    return (
        type(value) in (int, float)
        and 1 <= value <= MAX_LOCK_MINUTES
        and int(value) == value
    )


def effective_lock_minutes(value: Any) -> int:
    """Use the installation default for an unsupported legacy timeout."""
    return int(value) if valid_lock_minutes(value) else DEFAULT_LOCK_MINUTES
