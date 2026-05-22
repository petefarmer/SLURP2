"""Tests for sortable tables and CRUD web routes."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from erp_core.web.table_sort import apply_model_sort, next_sort_dir, parse_sort_params
from erp_core.models import Item


class TableSortTests(TestCase):
    def test_next_sort_dir_toggles(self):
        self.assertEqual(next_sort_dir('sku', 'sku', 'asc'), 'desc')
        self.assertEqual(next_sort_dir('name', 'sku', 'desc'), 'asc')

    def test_apply_model_sort_unknown_falls_back(self):
        qs = Item.objects.all()
        ordered = apply_model_sort(qs, 'bad', 'asc', {'sku': 'sku'}, default_order=('sku',))
        self.assertEqual(list(ordered.values_list('sku', flat=True)[:1]), list(qs.order_by('sku').values_list('sku', flat=True)[:1]))


class TableCrudRouteTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('tables', password='test')

    def test_fiscal_period_create_requires_login(self):
        url = reverse('web:fiscal-period-create')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)

    def test_items_table_partial_sort_params(self):
        self.client.force_login(self.user)
        url = reverse('web:inventory-items-table')
        resp = self.client.get(url, {'sort': 'name', 'dir': 'asc'})
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'sort-link', resp.content)
