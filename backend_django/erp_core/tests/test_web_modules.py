from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from erp_core.models import (
    AccountsPayable,
    AccountsReceivable,
    Customer,
    Invoice,
    ProductionBatch,
    SalesOrder,
    UserProfile,
    Vendor,
)
from erp_core.web.finance_ar_ap import build_ap_page_context, build_ar_page_context
from erp_core.web.production import build_batches_page_context
from erp_core.web.quality import build_vendors_page_context
from erp_core.web.sales import build_customers_page_context, build_sales_orders_page_context


class ModuleListHelperTests(TestCase):
    def setUp(self):
        item = self._item()
        ProductionBatch.objects.create(
            batch_number='BATCH-TEST-1',
            finished_good_item=item,
            quantity_produced=100,
            status='in_progress',
        )
        Vendor.objects.create(name='Vendor Alpha', approval_status='pending')
        Customer.objects.create(customer_id='C001', name='Customer One')
        SalesOrder.objects.create(
            so_number='SO-WEB-1',
            customer_name='Customer One',
            order_date=timezone.now(),
        )

    @staticmethod
    def _item():
        from erp_core.models import Item

        return Item.objects.create(
            sku='FG-WEB-1',
            name='Test FG',
            item_type='finished_good',
            unit_of_measure='lbs',
        )

    def test_batches_open_filter(self):
        ctx = build_batches_page_context(bucket='open')
        self.assertEqual(ctx['paginator'].count, 1)

    def test_vendors_search(self):
        ctx = build_vendors_page_context(search='alpha')
        self.assertEqual(ctx['paginator'].count, 1)

    def test_customers_list(self):
        ctx = build_customers_page_context()
        self.assertGreaterEqual(ctx['paginator'].count, 1)

    def test_sales_orders_list(self):
        ctx = build_sales_orders_page_context()
        self.assertEqual(ctx['paginator'].count, 1)


class ModuleWebViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='moduser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        self.client.login(username='moduser', password='secret123')

    def test_production_batches_page(self):
        response = self.client.get(reverse('web:production-batches'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Batch tickets')

    def test_quality_vendors_page(self):
        response = self.client.get(reverse('web:quality-vendors'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vendors')

    def test_sales_orders_page(self):
        response = self.client.get(reverse('web:sales-orders'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sales orders')

    def test_finance_receivable_page(self):
        inv = Invoice.objects.create(
            invoice_number='49990100',
            invoice_date=date.today(),
            due_date=date.today() + timedelta(days=30),
            grand_total=50.0,
        )
        AccountsReceivable.objects.create(
            customer_name='Test Co',
            invoice=inv,
            invoice_date=date.today(),
            due_date=date.today() + timedelta(days=30),
            original_amount=50.0,
            balance=50.0,
        )
        response = self.client.get(reverse('web:finance-receivable'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Accounts receivable')

    def test_finance_payable_page(self):
        AccountsPayable.objects.create(
            vendor_name='Vendor X',
            invoice_date=date.today(),
            due_date=date.today() + timedelta(days=30),
            original_amount=25.0,
            balance=25.0,
        )
        response = self.client.get(reverse('web:finance-payable'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Accounts payable')

    def test_module_indexes_redirect_to_default_list(self):
        redirects = {
            'inventory': 'inventory-items',
            'production': 'production-batches',
            'quality': 'quality-vendors',
            'sales': 'sales-orders',
            'finance': 'finance-dashboard',
        }
        for hub, target in redirects.items():
            response = self.client.get(reverse(f'web:{hub}'))
            self.assertRedirects(
                response,
                reverse(f'web:{target}'),
                fetch_redirect_response=False,
            )
