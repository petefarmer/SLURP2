"""
Test settings: build erp_core tables from models (skip erp_core migrations).

Legacy migration graph drops/recreates tables in state only; fresh test DBs fail mid-chain.
Web UI unit tests only need ORM models, not migration history.
"""

from wwi_erp.settings import *  # noqa: F401, F403

MIGRATION_MODULES = {
    **{app.split('.')[-1] if '.' in app else app: None for app in INSTALLED_APPS if app.startswith('django.contrib')},
    'erp_core': None,
}
