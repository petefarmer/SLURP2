"""
Align SQLite wwi_erp.db with erp_core models (missing tables/columns after drift).

Use when migrate reports nothing to apply but the app errors with
``no such table`` or ``no such column``.

  python manage.py repair_erp_schema
  python manage.py repair_erp_schema --dry-run
"""
from django.core.management.base import BaseCommand
from django.db import connection

from erp_core.sqlite_schema_repair import (
    _sqlite_columns,
    _sqlite_table_exists,
    repair_erp_sqlite_schema,
)


class Command(BaseCommand):
    help = 'Create missing erp_core tables/columns on SQLite (schema drift repair).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Report missing tables/columns without applying fixes.',
        )

    def handle(self, *args, **options):
        if connection.vendor != 'sqlite':
            self.stdout.write(self.style.WARNING('Only SQLite is supported.'))
            return

        if options['dry_run']:
            self._dry_run()
            return

        summary = repair_erp_sqlite_schema()
        self.stdout.write(
            self.style.SUCCESS(
                f"Created {len(summary['created_tables'])} table(s), "
                f"added {len(summary['added_columns'])} column(s)."
            )
        )
        for t in summary['created_tables']:
            self.stdout.write(f'  + table {t}')
        for c in summary['added_columns']:
            self.stdout.write(f'  + column {c}')
        for err in summary['errors']:
            self.stdout.write(self.style.ERROR(f'  ! {err}'))

    def _dry_run(self):
        from django.apps import apps

        missing_tables = []
        missing_cols = []
        with connection.cursor() as cursor:
            for model in apps.get_app_config('erp_core').get_models():
                table = model._meta.db_table
                if not _sqlite_table_exists(cursor, table):
                    missing_tables.append(table)
                    continue
                cols = _sqlite_columns(cursor, table)
                for field in model._meta.local_fields:
                    col = field.column
                    if col and col not in cols:
                        missing_cols.append(f'{table}.{col}')
            for model in apps.get_app_config('erp_core').get_models():
                for m2m in model._meta.many_to_many:
                    tname = m2m.remote_field.through._meta.db_table
                    if not _sqlite_table_exists(cursor, tname):
                        missing_tables.append(tname)

        self.stdout.write(f'Missing tables: {len(missing_tables)}')
        for t in sorted(missing_tables):
            self.stdout.write(f'  {t}')
        self.stdout.write(f'Missing columns: {len(missing_cols)}')
        for c in sorted(missing_cols):
            self.stdout.write(f'  {c}')
