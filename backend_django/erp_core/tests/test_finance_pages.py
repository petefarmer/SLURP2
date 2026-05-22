from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from erp_core.models import UserProfile


class FinancePageSmokeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='finuser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        self.client.login(username='finuser', password='secret123')

    def test_finance_pages_load(self):
        names = (
            'finance-dashboard',
            'finance-kpis',
            'finance-general-ledger',
            'finance-journal-entries',
            'finance-fiscal-periods',
            'finance-bank-reconciliation',
            'finance-invoices',
            'finance-receivable',
            'finance-payable',
            'finance-pricing',
            'finance-cost-master',
            'finance-reports',
            'finance-pl-actual',
            'finance-pl-proforma',
        )
        for name in names:
            response = self.client.get(reverse(f'web:{name}'))
            self.assertEqual(response.status_code, 200, name)
            self.assertContains(response, 'app-sidebar', msg_prefix=name)

    def test_proforma_with_status_query_param(self):
        response = self.client.get(reverse('web:finance-pl-proforma') + '?status=draft&q=test')
        self.assertEqual(response.status_code, 200)

    def test_finance_sidebar_groups(self):
        response = self.client.get(reverse('web:finance-dashboard'))
        self.assertContains(response, 'Overview')
        self.assertContains(response, 'Accounting')
        self.assertContains(response, 'Invoicing')
        self.assertContains(response, 'Pricing &amp; cost')
        self.assertContains(response, 'Reports')

    def test_general_ledger_has_journal_entry_actions(self):
        response = self.client.get(reverse('web:finance-general-ledger'))
        self.assertContains(response, 'Journal entry')
        self.assertContains(response, reverse('web:journal-entry-create'))

    def test_journal_entry_create_form_loads(self):
        response = self.client.get(reverse('web:journal-entry-create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Post to general ledger')
        self.assertContains(response, 'Save entry')
