from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from erp_core.models import UserProfile


class WorkflowPageSmokeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='wfuser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        self.client.login(username='wfuser', password='secret123')

    def test_inventory_workflow_pages(self):
        for name in (
            'check-in',
            'reverse-check-in',
            'indirect-checkout',
            'inventory-table',
            'purchase-orders',
            'po-create',
            'item-create',
            'activity-logs',
        ):
            response = self.client.get(reverse(f'web:{name}'))
            self.assertEqual(response.status_code, 200, name)

    def test_sales_workflow_pages(self):
        for name in ('sales-order-create', 'customer-create'):
            response = self.client.get(reverse(f'web:{name}'))
            self.assertEqual(response.status_code, 200, name)

    def test_other_workflow_pages(self):
        for name in (
            'repack-batch-create',
            'vendor-create',
            'record-payment',
            'journal-entry-create',
        ):
            response = self.client.get(reverse(f'web:{name}'))
            self.assertEqual(response.status_code, 200, name)

    def test_check_in_page_has_form(self):
        response = self.client.get(reverse('web:check-in'))
        self.assertContains(response, 'Check in inventory')
        self.assertContains(response, 'name="item_id"')

    def test_sales_order_create_page(self):
        response = self.client.get(reverse('web:sales-order-create'))
        self.assertContains(response, 'Create sales order')
        self.assertContains(response, 'line_item_0_item_id')
