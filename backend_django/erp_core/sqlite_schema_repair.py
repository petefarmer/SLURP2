"""SQLite DDL repairs when django_migrations is ahead of the physical schema (common on restored DBs)."""

from __future__ import annotations

from django.apps import apps
from django.db import connection


def _sqlite_table_exists(cursor, name: str) -> bool:
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=%s",
        [name],
    )
    return cursor.fetchone() is not None


def _sqlite_columns(cursor, table: str) -> set[str]:
    cursor.execute(f'PRAGMA table_info("{table}")')
    return {row[1] for row in cursor.fetchall()}


def ensure_invoice_tables_sqlite(cursor):
    """Create erp_core_invoice / erp_core_invoiceitem if missing; add 0049 columns."""
    if not _sqlite_table_exists(cursor, 'erp_core_invoice'):
        cursor.execute(
            """
            CREATE TABLE "erp_core_invoice" (
                "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                "invoice_number" varchar(100) NOT NULL UNIQUE,
                "invoice_type" varchar(20) NOT NULL,
                "customer_vendor_name" varchar(255) NOT NULL,
                "customer_vendor_id" varchar(100) NULL,
                "invoice_date" date NOT NULL,
                "due_date" date NULL,
                "status" varchar(20) NOT NULL,
                "subtotal" real NOT NULL,
                "tax_amount" real NOT NULL,
                "total_amount" real NOT NULL,
                "paid_amount" real NOT NULL,
                "notes" text NULL,
                "created_at" datetime NOT NULL,
                "updated_at" datetime NOT NULL
            )
            """
        )
    cols = _sqlite_columns(cursor, 'erp_core_invoice')
    for col_name, col_def in [
        ('freight', 'real NOT NULL DEFAULT 0'),
        ('tax', 'real NOT NULL DEFAULT 0'),
        ('discount', 'real NOT NULL DEFAULT 0'),
        ('grand_total', 'real NOT NULL DEFAULT 0'),
    ]:
        if col_name not in cols:
            cursor.execute(
                f'ALTER TABLE erp_core_invoice ADD COLUMN {col_name} {col_def}'
            )


def _repair_with_editor(editor, summary: dict[str, list[str]]) -> None:
    app_config = apps.get_app_config('erp_core')
    models = list(app_config.get_models())
    conn = editor.connection

    for model in models:
        table = model._meta.db_table
        with conn.cursor() as cursor:
            exists = _sqlite_table_exists(cursor, table)

        if not exists:
            try:
                editor.create_model(model)
                summary['created_tables'].append(table)
            except Exception as exc:
                summary['errors'].append(f'create {table}: {exc}')
            continue

        with conn.cursor() as cursor:
            existing_cols = _sqlite_columns(cursor, table)

        for field in model._meta.local_fields:
            col = field.column
            if not col or col in existing_cols:
                continue
            try:
                editor.add_field(model, field)
                summary['added_columns'].append(f'{table}.{col}')
                existing_cols.add(col)
            except Exception as exc:
                if 'duplicate column' in str(exc).lower():
                    continue
                summary['errors'].append(f'add {table}.{col}: {exc}')

    for model in models:
        for m2m in model._meta.many_to_many:
            through = m2m.remote_field.through
            tname = through._meta.db_table
            with conn.cursor() as cursor:
                if _sqlite_table_exists(cursor, tname):
                    continue
            try:
                editor.create_model(through)
                summary['created_tables'].append(tname)
            except Exception as exc:
                summary['errors'].append(f'create m2m {tname}: {exc}')


def repair_erp_sqlite_schema(schema_editor=None) -> dict[str, list[str]]:
    """
    Bring SQLite erp_core tables/columns in line with models.py.

    Idempotent: safe to run on every migrate or via ``manage.py repair_erp_schema``.
    """
    conn = schema_editor.connection if schema_editor is not None else connection
    summary: dict[str, list[str]] = {
        'created_tables': [],
        'added_columns': [],
        'errors': [],
    }
    if conn.vendor != 'sqlite':
        return summary

    with conn.cursor() as cursor:
        ensure_invoice_tables_sqlite(cursor)

    if schema_editor is not None:
        _repair_with_editor(schema_editor, summary)
    else:
        with conn.schema_editor() as editor:
            _repair_with_editor(editor, summary)

    return summary
