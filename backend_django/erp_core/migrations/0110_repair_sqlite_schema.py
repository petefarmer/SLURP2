# Idempotent SQLite repair: django_migrations can list 0083–0109 as applied while
# tables/columns were never created (restored DB, manual copy, or state-only migrations).

from django.db import migrations

from erp_core.sqlite_schema_repair import repair_erp_sqlite_schema


def repair_schema(apps, schema_editor):
    repair_erp_sqlite_schema(schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('erp_core', '0109_shipment_combined_shipment_key'),
    ]

    operations = [
        migrations.RunPython(repair_schema, migrations.RunPython.noop),
    ]
