# Add Vendor address fields (street_address, city, state, zip_code, country)
# so DB matches the model and /api/vendors/ can serialize without OperationalError.
# RunPython skips columns that already exist (common on drifted SQLite DBs).

from django.db import migrations, models, connection


VENDOR_ADDRESS_COLUMNS = [
    ('street_address', 'VARCHAR(255) NULL'),
    ('city', 'VARCHAR(100) NULL'),
    ('state', 'VARCHAR(50) NULL'),
    ('zip_code', 'VARCHAR(20) NULL'),
    ('country', "VARCHAR(100) NULL DEFAULT 'USA'"),
]


def add_vendor_address_columns(apps, schema_editor):
    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='erp_core_vendor'")
        if not cursor.fetchone():
            return
        cursor.execute('PRAGMA table_info(erp_core_vendor)')
        existing = {row[1] for row in cursor.fetchall()}
        for col_name, col_type in VENDOR_ADDRESS_COLUMNS:
            if col_name not in existing:
                cursor.execute(
                    f'ALTER TABLE erp_core_vendor ADD COLUMN {col_name} {col_type}'
                )


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('erp_core', '0073_service_vendor_contacts_notify_party'),
    ]

    operations = [
        migrations.RunPython(add_vendor_address_columns, noop),
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.AddField(
                    model_name='vendor',
                    name='street_address',
                    field=models.CharField(blank=True, help_text='Street address', max_length=255, null=True),
                ),
                migrations.AddField(
                    model_name='vendor',
                    name='city',
                    field=models.CharField(blank=True, max_length=100, null=True),
                ),
                migrations.AddField(
                    model_name='vendor',
                    name='state',
                    field=models.CharField(blank=True, max_length=50, null=True),
                ),
                migrations.AddField(
                    model_name='vendor',
                    name='zip_code',
                    field=models.CharField(blank=True, max_length=20, null=True),
                ),
                migrations.AddField(
                    model_name='vendor',
                    name='country',
                    field=models.CharField(blank=True, default='USA', max_length=100, null=True),
                ),
            ],
        ),
    ]
