from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from erp_core.models import Item, UserProfile
from erp_core.web.views import ITEMS_PAGE_SIZE, build_items_page_context


class BuildItemsPageContextTests(TestCase):
    def setUp(self):
        Item.objects.create(
            sku='ABC-1',
            name='Alpha Widget',
            item_type='raw_material',
            unit_of_measure='lbs',
            vendor='Vendor A',
        )
        Item.objects.create(
            sku='XYZ-9',
            name='Zulu Part',
            item_type='finished_good',
            unit_of_measure='ea',
            vendor='Vendor B',
        )

    def test_empty_query_returns_all_ordered(self):
        ctx = build_items_page_context('', 1)
        self.assertEqual(ctx['paginator'].count, 2)
        skus = [i.sku for i in ctx['page'].object_list]
        self.assertEqual(skus, ['ABC-1', 'XYZ-9'])

    def test_search_filters_by_sku(self):
        ctx = build_items_page_context('xyz', 1)
        self.assertEqual(ctx['paginator'].count, 1)
        self.assertEqual(ctx['page'].object_list[0].sku, 'XYZ-9')

    def test_invalid_page_defaults_to_page_one(self):
        ctx = build_items_page_context('', 'not-a-number')
        self.assertEqual(ctx['page'].number, 1)


class WebViewsAuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='webuser', password='secret123')
        UserProfile.objects.create(user=self.user, role='operator')

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('web:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_login_success_redirects_home(self):
        response = self.client.post(
            reverse('web:login'),
            {'username': 'webuser', 'password': 'secret123'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/')

    def test_dashboard_shows_nav_when_authenticated(self):
        self.client.login(username='webuser', password='secret123')
        response = self.client.get(reverse('web:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Inventory')
        self.assertContains(response, 'webuser')
        self.assertContains(response, 'finance-kpi-grid')
        self.assertContains(response, 'Overview as of')


class ItemsTablePartialTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='itemsuser', password='secret123')
        for i in range(ITEMS_PAGE_SIZE + 2):
            Item.objects.create(
                sku=f'SKU-{i:03d}',
                name=f'Item {i}',
                item_type='raw_material',
                unit_of_measure='lbs',
            )

    def test_partial_requires_login(self):
        url = reverse('web:inventory-items-table')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_partial_returns_table_html(self):
        self.client.login(username='itemsuser', password='secret123')
        response = self.client.get(reverse('web:inventory-items-table'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-table')
        self.assertContains(response, 'SKU-000')

    def test_partial_pagination_page_two(self):
        self.client.login(username='itemsuser', password='secret123')
        response = self.client.get(
            reverse('web:inventory-items-table'),
            {'page': 2},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Page 2 of')
