from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from erp_core.models import Item, SalesOrder, SalesOrderItem, UserProfile


class SalesOrderActionWebTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='souser', password='secret123', is_staff=True)
        UserProfile.objects.create(user=self.user, role='admin')
        self.item = Item.objects.create(
            sku='SO-ITEM',
            name='Widget',
            item_type='finished_good',
            unit_of_measure='ea',
        )
        self.order = SalesOrder.objects.create(
            so_number='SO-ACT-1',
            customer_name='Acme',
            order_date=timezone.now(),
            status='draft',
        )
        SalesOrderItem.objects.create(
            sales_order=self.order,
            item=self.item,
            quantity_ordered=1,
            quantity_allocated=0,
        )

    def test_issue_action_redirects_and_updates_status(self):
        self.client.login(username='souser', password='secret123')
        url = reverse('web:sales-order-issue', kwargs={'pk': self.order.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'issued')

    def test_cancel_action(self):
        self.order.status = 'issued'
        self.order.save()
        self.client.login(username='souser', password='secret123')
        response = self.client.post(reverse('web:sales-order-cancel', kwargs={'pk': self.order.pk}))
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'cancelled')
