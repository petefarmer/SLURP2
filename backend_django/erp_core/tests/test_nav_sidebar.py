from django.contrib.auth.models import User
from django.test import TestCase

from erp_core.models import UserProfile
from erp_core.web.nav_sidebar import (
    build_sidebar_context,
    nav_section_from_path,
    sidebar_active_key,
)


class NavSidebarLogicTests(TestCase):
    def test_section_from_path(self):
        self.assertEqual(nav_section_from_path('/sales/orders/'), 'sales')
        self.assertEqual(nav_section_from_path('/inventory/lots/'), 'inventory')
        self.assertEqual(nav_section_from_path('/'), '')

    def test_active_key_for_detail(self):
        self.assertEqual(sidebar_active_key('lot-detail'), 'lots')
        self.assertEqual(sidebar_active_key('sales-order-detail'), 'orders')

    def test_build_sidebar_lists_and_actions(self):
        ctx = build_sidebar_context('/inventory/check-in/', 'check-in')
        self.assertTrue(ctx['show_sidebar'])
        self.assertEqual(ctx['nav_section'], 'inventory')
        list_labels = [i['label'] for i in ctx['sidebar_lists']]
        action_labels = [i['label'] for i in ctx['sidebar_actions']]
        self.assertIn('Items', list_labels)
        self.assertIn('Check in', action_labels)
        self.assertTrue(any(i['active'] for i in ctx['sidebar_actions']))


class NavSidebarTemplateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='navuser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        self.client.login(username='navuser', password='secret123')

    def test_sales_orders_page_has_sidebar(self):
        response = self.client.get('/sales/orders/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'app-sidebar')
        self.assertContains(response, 'Sales orders')
        self.assertContains(response, 'sidebar-link active')

    def test_finance_dashboard_sidebar(self):
        response = self.client.get('/finance/dashboard/')
        self.assertContains(response, 'General Ledger')
        self.assertContains(response, 'P&amp;L Actual')

    def test_dashboard_has_no_sidebar(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'app-sidebar')
