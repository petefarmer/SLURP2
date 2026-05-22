# Add sales_order_item and rename line_total to total on InvoiceItem (align DB with full schema)
#
# Migration 0019 deleted Invoice/InvoiceItem from SQLite; 0019_recreate_invoice_state only
# restored Django state. Fresh databases can reach 0054 with no erp_core_invoiceitem table.

from django.db import migrations, models


def _sqlite_table_exists(cursor, table: str) -> bool:
    # Use %s placeholders — Django SQLite debug_sql breaks on "?".
    cursor.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=%s",
        [table],
    )
    return cursor.fetchone() is not None


def _sqlite_columns(cursor, table: str) -> set[str]:
    cursor.execute(f'PRAGMA table_info("{table}")')
    return {row[1] for row in cursor.fetchall()}


def _forward_invoiceitem_db(apps, schema_editor):
    """Idempotent SQLite repair: create table if missing, then align columns."""
    if schema_editor.connection.vendor != 'sqlite':
        InvoiceItem = apps.get_model('erp_core', 'InvoiceItem')
        table = InvoiceItem._meta.db_table
        with schema_editor.connection.cursor() as cursor:
            if not _sqlite_table_exists(cursor, table):
                schema_editor.create_model(InvoiceItem)
            cols = _sqlite_columns(cursor, table)
        # Non-sqlite: use schema_editor for missing pieces
        if 'sales_order_item_id' not in cols:
            field = InvoiceItem._meta.get_field('sales_order_item')
            schema_editor.add_field(InvoiceItem, field)
        if 'line_total' in cols and 'total' not in cols:
            schema_editor.alter_field(
                InvoiceItem,
                InvoiceItem._meta.get_field('line_total'),
                InvoiceItem._meta.get_field('total'),
            )
        return

    table = 'erp_core_invoiceitem'
    with schema_editor.connection.cursor() as cursor:
        if not _sqlite_table_exists(cursor, table):
            cursor.execute(
                """
                CREATE TABLE "erp_core_invoiceitem" (
                    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                    "description" varchar(255) NOT NULL,
                    "quantity" real NOT NULL,
                    "unit_price" real NOT NULL,
                    "line_total" real NOT NULL,
                    "notes" text NULL,
                    "invoice_id" bigint NOT NULL REFERENCES "erp_core_invoice" ("id")
                        DEFERRABLE INITIALLY DEFERRED,
                    "item_id" bigint NULL REFERENCES "erp_core_item" ("id")
                        DEFERRABLE INITIALLY DEFERRED
                )
                """
            )
            cursor.execute(
                'CREATE INDEX IF NOT EXISTS "erp_core_invoiceitem_invoice_id_d9fdf435" '
                'ON "erp_core_invoiceitem" ("invoice_id")'
            )
            cursor.execute(
                'CREATE INDEX IF NOT EXISTS "erp_core_invoiceitem_item_id_e3150324" '
                'ON "erp_core_invoiceitem" ("item_id")'
            )

        cols = _sqlite_columns(cursor, table)

        if 'sales_order_item_id' not in cols:
            cursor.execute(
                f'ALTER TABLE "{table}" ADD COLUMN "sales_order_item_id" bigint NULL '
                'REFERENCES "erp_core_salesorderitem" ("id") DEFERRABLE INITIALLY DEFERRED'
            )
            cols = _sqlite_columns(cursor, table)

        if 'line_total' in cols and 'total' not in cols:
            cursor.execute(
                f'ALTER TABLE "{table}" RENAME COLUMN "line_total" TO "total"'
            )


def _backward_invoiceitem_db(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('erp_core', '0053_add_bank_reconciliation'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunPython(
                    _forward_invoiceitem_db,
                    _backward_invoiceitem_db,
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name='invoiceitem',
                    name='sales_order_item',
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=models.CASCADE,
                        related_name='invoice_items',
                        to='erp_core.salesorderitem',
                    ),
                ),
                migrations.RenameField(
                    model_name='invoiceitem',
                    old_name='line_total',
                    new_name='total',
                ),
            ],
        ),
    ]
