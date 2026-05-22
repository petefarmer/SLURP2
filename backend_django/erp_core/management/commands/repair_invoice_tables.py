"""
Recreate SQLite tables dropped by migration 0019 but only re-added to Django state.

Affected: invoice, journal entry (+ fiscal period for JE FK).

Run before migrate when you see:
  no such table: erp_core_invoice
  no such table: erp_core_journalentry

Example:
  python manage.py repair_invoice_tables --dry-run
  python manage.py repair_invoice_tables
  python manage.py migrate
"""
from django.core.management.base import BaseCommand
from django.db import connection

from erp_core.sqlite_schema_repair import ensure_invoice_tables_sqlite

INVOICEITEM_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS "erp_core_invoiceitem" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "description" varchar(255) NOT NULL,
    "quantity" real NOT NULL,
    "unit_price" real NOT NULL,
    "total" real NOT NULL,
    "notes" text NULL,
    "invoice_id" bigint NOT NULL REFERENCES "erp_core_invoice" ("id") DEFERRABLE INITIALLY DEFERRED,
    "item_id" bigint NULL REFERENCES "erp_core_item" ("id") DEFERRABLE INITIALLY DEFERRED,
    "sales_order_item_id" bigint NULL REFERENCES "erp_core_salesorderitem" ("id") DEFERRABLE INITIALLY DEFERRED
)
"""

FISCALPERIOD_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS "erp_core_fiscalperiod" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "period_name" varchar(50) NOT NULL UNIQUE,
    "start_date" date NOT NULL,
    "end_date" date NOT NULL,
    "is_closed" bool NOT NULL,
    "closed_date" datetime NULL,
    "closed_by" varchar(100) NULL,
    "notes" text NULL,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL
)
"""

JOURNALENTRY_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS "erp_core_journalentry" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "entry_number" varchar(100) NOT NULL UNIQUE,
    "entry_date" date NOT NULL,
    "description" text NOT NULL,
    "reference_number" varchar(100) NULL,
    "reference_type" varchar(50) NULL,
    "status" varchar(20) NOT NULL DEFAULT 'draft',
    "fiscal_period_id" bigint NULL REFERENCES "erp_core_fiscalperiod" ("id") DEFERRABLE INITIALLY DEFERRED,
    "created_by" varchar(100) NULL,
    "posted_by" varchar(100) NULL,
    "posted_at" datetime NULL,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL
)
"""

JOURNALENTRYLINE_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS "erp_core_journalentryline" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "debit_credit" varchar(10) NOT NULL,
    "amount" real NOT NULL,
    "description" varchar(255) NULL,
    "account_id" bigint NOT NULL REFERENCES "erp_core_account" ("id") DEFERRABLE INITIALLY DEFERRED,
    "journal_entry_id" bigint NOT NULL REFERENCES "erp_core_journalentry" ("id") DEFERRABLE INITIALLY DEFERRED
)
"""

INVOICE_INDEX_SQL = [
    'CREATE INDEX IF NOT EXISTS "erp_core_invoiceitem_invoice_id_d9fdf435" ON "erp_core_invoiceitem" ("invoice_id")',
    'CREATE INDEX IF NOT EXISTS "erp_core_invoiceitem_item_id_e3150324" ON "erp_core_invoiceitem" ("item_id")',
]

JOURNAL_INDEX_SQL = [
    'CREATE INDEX IF NOT EXISTS "erp_core_journalentryline_account_id_2019fb24" ON "erp_core_journalentryline" ("account_id")',
    'CREATE INDEX IF NOT EXISTS "erp_core_journalentryline_journal_entry_id_feb3c093" ON "erp_core_journalentryline" ("journal_entry_id")',
]

# CRM tables (0064 state-only); schema matches erp_core.views._create_customer_table / _create_crm_tables
CUSTOMER_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS erp_core_customer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    contact_name VARCHAR(255),
    email VARCHAR(254),
    phone VARCHAR(50),
    address TEXT,
    city VARCHAR(100),
    state VARCHAR(50),
    zip_code VARCHAR(20),
    country VARCHAR(100) DEFAULT 'USA',
    bill_to_address TEXT,
    bill_to_city VARCHAR(100),
    bill_to_state VARCHAR(50),
    bill_to_zip_code VARCHAR(20),
    bill_to_country VARCHAR(100),
    payment_terms VARCHAR(50),
    notes TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

CUSTOMER_INDEX_SQL = [
    'CREATE INDEX IF NOT EXISTS erp_core_customer_customer_id ON erp_core_customer(customer_id)',
]

CUSTOMERNUMBERSEQUENCE_SQL = """
CREATE TABLE IF NOT EXISTS erp_core_customernumbersequence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sequence_number INTEGER NOT NULL DEFAULT 0,
    last_updated DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

SHIPTOLOCATION_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS erp_core_shiptolocation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    location_name VARCHAR(255) NOT NULL,
    contact_name VARCHAR(255),
    email VARCHAR(254),
    phone VARCHAR(50),
    address TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(50),
    zip_code VARCHAR(20) NOT NULL,
    country VARCHAR(100) DEFAULT 'USA',
    is_default BOOLEAN DEFAULT 0,
    is_active BOOLEAN DEFAULT 1,
    notes TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

CUSTOMERCONTACT_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS erp_core_customercontact (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    title VARCHAR(100),
    contact_type VARCHAR(20) DEFAULT 'general',
    emails TEXT DEFAULT '[]',
    phone VARCHAR(50),
    mobile VARCHAR(50),
    is_primary BOOLEAN DEFAULT 0,
    is_ap_contact BOOLEAN DEFAULT 0,
    is_purchasing_contact BOOLEAN DEFAULT 0,
    is_active BOOLEAN DEFAULT 1,
    notes TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


def _table_exists(cursor, name):
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=%s",
        [name],
    )
    return cursor.fetchone() is not None


class Command(BaseCommand):
    help = 'Create missing invoice / journal / CRM SQLite tables (0019/0064 drift repair).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Report only; do not create tables.',
        )

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        if connection.vendor != 'sqlite':
            self.stdout.write(self.style.ERROR('This command only supports SQLite.'))
            return

        plans = []
        with connection.cursor() as cursor:
            if not _table_exists(cursor, 'erp_core_invoice'):
                plans.append('erp_core_invoice')
            if not _table_exists(cursor, 'erp_core_invoiceitem'):
                plans.append('erp_core_invoiceitem')
            if not _table_exists(cursor, 'erp_core_fiscalperiod'):
                plans.append('erp_core_fiscalperiod')
            if not _table_exists(cursor, 'erp_core_journalentry'):
                plans.append('erp_core_journalentry')
            if not _table_exists(cursor, 'erp_core_journalentryline'):
                plans.append('erp_core_journalentryline')
            if not _table_exists(cursor, 'erp_core_customer'):
                plans.append('erp_core_customer')
            if not _table_exists(cursor, 'erp_core_customernumbersequence'):
                plans.append('erp_core_customernumbersequence')
            if not _table_exists(cursor, 'erp_core_shiptolocation'):
                plans.append('erp_core_shiptolocation')
            if not _table_exists(cursor, 'erp_core_customercontact'):
                plans.append('erp_core_customercontact')

        if not plans:
            self.stdout.write(self.style.SUCCESS('All repaired tables already exist.'))
            return

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN — would create:'))
            for name in plans:
                self.stdout.write(f'  - {name}')
            return

        with connection.cursor() as cursor:
            if 'erp_core_invoice' in plans:
                ensure_invoice_tables_sqlite(cursor)
                self.stdout.write(self.style.SUCCESS('Created/repaired erp_core_invoice'))
            if 'erp_core_invoiceitem' in plans:
                cursor.execute(INVOICEITEM_CREATE_SQL)
                for sql in INVOICE_INDEX_SQL:
                    cursor.execute(sql)
                self.stdout.write(self.style.SUCCESS('Created erp_core_invoiceitem'))
            if 'erp_core_fiscalperiod' in plans:
                cursor.execute(FISCALPERIOD_CREATE_SQL)
                self.stdout.write(self.style.SUCCESS('Created erp_core_fiscalperiod'))
            if 'erp_core_journalentry' in plans:
                cursor.execute(JOURNALENTRY_CREATE_SQL)
                self.stdout.write(self.style.SUCCESS('Created erp_core_journalentry'))
            if 'erp_core_journalentryline' in plans:
                cursor.execute(JOURNALENTRYLINE_CREATE_SQL)
                for sql in JOURNAL_INDEX_SQL:
                    cursor.execute(sql)
                self.stdout.write(self.style.SUCCESS('Created erp_core_journalentryline'))
            if 'erp_core_customer' in plans:
                cursor.execute(CUSTOMER_CREATE_SQL)
                for sql in CUSTOMER_INDEX_SQL:
                    cursor.execute(sql)
                self.stdout.write(self.style.SUCCESS('Created erp_core_customer'))
            if 'erp_core_customernumbersequence' in plans:
                cursor.execute(CUSTOMERNUMBERSEQUENCE_SQL)
                cursor.execute(
                    'INSERT OR IGNORE INTO erp_core_customernumbersequence '
                    '(id, sequence_number, last_updated) VALUES (1, 0, CURRENT_TIMESTAMP)'
                )
                self.stdout.write(self.style.SUCCESS('Created erp_core_customernumbersequence'))
            if 'erp_core_shiptolocation' in plans:
                cursor.execute(SHIPTOLOCATION_CREATE_SQL)
                self.stdout.write(self.style.SUCCESS('Created erp_core_shiptolocation'))
            if 'erp_core_customercontact' in plans:
                cursor.execute(CUSTOMERCONTACT_CREATE_SQL)
                self.stdout.write(self.style.SUCCESS('Created erp_core_customercontact'))

        self.stdout.write('Run: python manage.py migrate')
