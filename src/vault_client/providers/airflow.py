"""Airflow Variable provider.

This module is optional: it imports Airflow lazily. If Airflow is not installed
(or Variables are not available), functions return None.
"""

from __future__ import annotations

from typing import Optional


def get_airflow_variable(key: str) -> Optional[str]:
    # Airflow 2.x classic
    try:
        from airflow.models import Variable  # type: ignore

        val = Variable.get(key, default_var=None)
        if val:
            return val
        return None
    except Exception:
        pass

    # Airflow SDK-style (some environments)
    try:
        from airflow.sdk import Variable  # type: ignore

        val = Variable.get(key, None)
        if val:
            return val
        return None
    except Exception:
        return None
