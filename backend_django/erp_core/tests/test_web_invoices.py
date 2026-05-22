from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from erp_core.models import Invoice, SalesOrder, UserProfile
from erp_core.web.invoices import (
    build_invoices_page_context,
    mark_sent_invoices_overdue,
    status_display,
    validate_status_change,
)


def _make_invoice(**kwargs):
    defaults = {
        'invoice_number': '49990001',
        'invoice_date': date.today(),
        'due_date': date.today() + timedelta(days=30),
        'status': 'draft',
        'customer_vendor_name': 'Acme Corp',
        'grand_total': 100.0,
    }
    defaults.update(kwargs)
    return Invoice.objects.create(**defaults)


class InvoiceHelperTests(TestCase):
    def test_status_display_maps_sent_to_issued(self):
        self.assertEqual(status_display('sent'), 'Issued')

    def test_mark_sent_overdue_updates_past_due(self):
        inv = _make_invoice(invoice_number='49990002', status='sent')
        Invoice.objects.filter(pk=inv.pk).update(
            due_date=date.today() - timedelta(days=1),
        )
        updated = mark_sent_invoices_overdue()
        self.assertEqual(updated, 1)
        inv.refresh_from_db()
        self.assertEqual(inv.status, 'overdue')

    def test_validate_sent_requires_carrier_and_tracking(self):
        so = SalesOrder.objects.create(
            so_number='SO-TEST-1',
            customer_name='Acme',
            order_date=timezone.now(),
        )
        inv = _make_invoice(invoice_number='49990003', sales_order=so)
        err = validate_status_change(inv, 'sent')
        self.assertIn('Carrier', err)

    def test_build_invoices_page_context_filters_status(self):
        _make_invoice(invoice_number='49990004', status='draft')
        _make_invoice(invoice_number='49990005', status='paid')
        ctx = build_invoices_page_context(status='paid')
        numbers = [i.invoice_number for i in ctx['page'].object_list]
        self.assertEqual(numbers, ['49990005'])


class FinanceInvoicesWebTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='finuser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        _make_invoice(invoice_number='49990010', customer_vendor_name='Beta LLC')

    def test_invoices_list_requires_login(self):
        response = self.client.get(reverse('web:finance-invoices'))
        self.assertEqual(response.status_code, 302)

    def test_invoices_list_renders(self):
        self.client.login(username='finuser', password='secret123')
        response = self.client.get(reverse('web:finance-invoices'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invoices')
        self.assertContains(response, '1 draft')
        self.assertContains(response, 'invoices-table-container')

    def test_invoices_table_partial(self):
        self.client.login(username='finuser', password='secret123')
        response = self.client.get(reverse('web:finance-invoices-table'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Beta LLC')

    def test_invoice_detail(self):
        inv = Invoice.objects.get(invoice_number='49990010')
        self.client.login(username='finuser', password='secret123')
        response = self.client.get(reverse('web:invoice-detail', kwargs={'pk': inv.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '49990010')

    def test_status_update_via_post(self):
        inv = Invoice.objects.get(invoice_number='49990010')
        self.client.login(username='finuser', password='secret123')
        response = self.client.post(
            reverse('web:invoice-status', kwargs={'pk': inv.pk}),
            {'new_status': 'cancelled'},
        )
        self.assertEqual(response.status_code, 302)
        inv.refresh_from_db()
        self.assertEqual(inv.status, 'cancelled')
