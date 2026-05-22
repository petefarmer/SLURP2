from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from erp_core.models import Item, Lot, UserProfile
from erp_core.web.inventory_lots import build_lots_page_context
from erp_core.web.sales_allocate import build_fifo_allocate_payload


class LotVisibilityTests(TestCase):
    def test_on_hand_visible(self):
        item = Item.objects.create(
            sku='RM-1', name='Raw', item_type='raw_material', unit_of_measure='lbs'
        )
        Lot.objects.create(
            lot_number='LOT-A',
            item=item,
            quantity=100,
            quantity_remaining=50,
            received_date=timezone.now(),
            status='accepted',
        )
        ctx = build_lots_page_context(on_hand_only=True)
        self.assertEqual(ctx['paginator'].count, 1)


class InventoryLotsWebTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='lotuser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        item = Item.objects.create(
            sku='FG-2', name='FG', item_type='finished_good', unit_of_measure='lbs'
        )
        Lot.objects.create(
            lot_number='LOT-WEB',
            item=item,
            quantity=10,
            quantity_remaining=8,
            received_date=timezone.now(),
            status='accepted',
        )

    def test_lots_page_requires_login(self):
        self.assertEqual(self.client.get(reverse('web:inventory-lots')).status_code, 302)

    def test_lots_page_renders(self):
        self.client.login(username='lotuser', password='secret123')
        response = self.client.get(reverse('web:inventory-lots'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lots')

    def test_lots_table_partial(self):
        self.client.login(username='lotuser', password='secret123')
        response = self.client.get(reverse('web:inventory-lots-table'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'LOT-WEB')


class FifoAllocateTests(TestCase):
    def test_build_fifo_payload_allocates_oldest_first(self):
        from erp_core.models import SalesOrder, SalesOrderItem

        item = Item.objects.create(
            sku='FG-3', name='Product', item_type='finished_good', unit_of_measure='lbs'
        )
        old = Lot.objects.create(
            lot_number='OLD',
            item=item,
            quantity=5,
            quantity_remaining=5,
            received_date=timezone.now() - timedelta(days=10),
            status='accepted',
        )
        Lot.objects.create(
            lot_number='NEW',
            item=item,
            quantity=5,
            quantity_remaining=5,
            received_date=timezone.now(),
            status='accepted',
        )
        so = SalesOrder.objects.create(
            so_number='SO-FIFO',
            customer_name='Test',
            order_date=timezone.now(),
            status='issued',
        )
        SalesOrderItem.objects.create(
            sales_order=so, item=item, quantity_ordered=3, quantity_allocated=0
        )
        payload = build_fifo_allocate_payload(so)
        allocs = payload['items'][0]['allocations']
        self.assertEqual(len(allocs), 1)
        self.assertEqual(allocs[0]['lot_id'], old.id)
        self.assertEqual(allocs[0]['quantity'], 3)
