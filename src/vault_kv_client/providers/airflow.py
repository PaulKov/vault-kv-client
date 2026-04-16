"""Airflow Variable provider.

The dependency is optional and imported lazily so the core package remains
usable outside Airflow environments.
"""

from __future__ import annotations

from typing import Optional


def get_airflow_variable(key: str) -> Optional[str]:
    """Read an Airflow variable when Airflow is installed, otherwise return ``None``."""

    try:
        from airflow.models import Variable

        value = Variable.get(key, default_var=None)
        if value:
            return value
    except Exception:
        pass

    try:
        from airflow.sdk import Variable

        value = Variable.get(key, None)
        if value:
            return value
    except Exception:
        pass

    return None
