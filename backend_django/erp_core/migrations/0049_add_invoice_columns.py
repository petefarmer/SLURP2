# Generated migration to add missing Invoice columns

from django.db import migrations, models, connection

from erp_core.sqlite_schema_repair import ensure_invoice_tables_sqlite


def forwards(apps, schema_editor):
    if connection.vendor == 'sqlite':
        with connection.cursor() as cursor:
            ensure_invoice_tables_sqlite(cursor)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('erp_core', '0048_add_tariff_to_item'),
    ]

    operations = [
        migrations.RunPython(forwards, noop),
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.AddField(
                    model_name='invoice',
                    name='freight',
                    field=models.FloatField(default=0.0),
                ),
                migrations.AddField(
                    model_name='invoice',
                    name='tax',
                    field=models.FloatField(default=0.0),
                ),
                migrations.AddField(
                    model_name='invoice',
                    name='discount',
                    field=models.FloatField(default=0.0),
                ),
                migrations.AddField(
                    model_name='invoice',
                    name='grand_total',
                    field=models.FloatField(default=0.0),
                ),
            ],
        ),
    ]
