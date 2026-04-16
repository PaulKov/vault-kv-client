"""Compatibility wrapper for ``vault_client.providers.airflow``."""

from __future__ import annotations

from .._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.providers.airflow import get_airflow_variable  # noqa: E402

__all__ = ["get_airflow_variable"]
