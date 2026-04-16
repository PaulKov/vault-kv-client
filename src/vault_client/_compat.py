"""Helpers for the deprecated ``vault_client`` compatibility package."""

from __future__ import annotations

import warnings

_WARNED = False


def warn_legacy_import() -> None:
    """Emit a one-time deprecation warning for the legacy package name."""

    global _WARNED
    if _WARNED:
        return

    warnings.warn(
        "`vault_client` is deprecated and will be removed in a future release. "
        "Use `vault_kv_client` instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    _WARNED = True
