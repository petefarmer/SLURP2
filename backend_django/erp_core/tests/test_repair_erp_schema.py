from django.test import TransactionTestCase

from erp_core.sqlite_schema_repair import repair_erp_sqlite_schema


class RepairErpSchemaTests(TransactionTestCase):
    def test_repair_idempotent_on_test_database(self):
        first = repair_erp_sqlite_schema()
        second = repair_erp_sqlite_schema()
        self.assertEqual(second['created_tables'], [])
        self.assertEqual(second['errors'], [])
        # Second run should not re-add columns from first run
        self.assertEqual(len(second['added_columns']), 0)
