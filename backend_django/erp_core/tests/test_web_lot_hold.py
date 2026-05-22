from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from erp_core.models import Item, Lot, UserProfile
from erp_core.web.lot_hold_views import parse_coa_release_post


class ParseCoaReleasePostTests(SimpleTestCase):
    def test_builds_line_results_and_qc(self):
        class Post(dict):
            def get(self, key, default=None):
                return super().get(key, default)

        post = Post({
            'coa_line_1_result': 'Negative',
            'coa_line_2_result': '5.2',
            'coa_qc_result_value': '98.5',
        })
        coa = parse_coa_release_post(post, [1, 2])
        self.assertEqual(len(coa['line_results']), 2)
        self.assertEqual(coa['line_results'][0]['item_line_id'], 1)
        self.assertEqual(coa['qc_result_value'], '98.5')


class LotHoldWebViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='holduser', password='secret123')
        UserProfile.objects.create(user=self.user, role='admin')
        self.client.login(username='holduser', password='secret123')
        self.item = Item.objects.create(
            sku='RM-HOLD-1',
            name='Hold test RM',
            item_type='raw_material',
            unit_of_measure='lbs',
        )
        self.lot = Lot.objects.create(
            lot_number='LOT-HOLD-1',
            item=self.item,
            quantity=100,
            quantity_remaining=100,
            received_date=timezone.now(),
            status='accepted',
        )

    def test_put_on_hold_page(self):
        response = self.client.get(reverse('web:lot-put-on-hold', kwargs={'pk': self.lot.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Put on hold')

    def test_put_on_hold_post(self):
        response = self.client.post(
            reverse('web:lot-put-on-hold', kwargs={'pk': self.lot.pk}),
            {'quantity': '25'},
        )
        self.assertEqual(response.status_code, 302)
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.quantity_on_hold, 25.0)

    def test_release_from_hold_page_after_hold(self):
        self.lot.quantity_on_hold = 25.0
        self.lot.on_hold = True
        self.lot.save()
        response = self.client.get(
            reverse('web:lot-release-from-hold', kwargs={'pk': self.lot.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Release from hold')

    def test_release_from_hold_post(self):
        self.lot.quantity_on_hold = 25.0
        self.lot.on_hold = True
        self.lot.save()
        response = self.client.post(
            reverse('web:lot-release-from-hold', kwargs={'pk': self.lot.pk}),
            {'quantity': '10'},
        )
        self.assertEqual(response.status_code, 302)
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.quantity_on_hold, 15.0)

    def test_lot_detail_shows_hold_actions(self):
        response = self.client.get(reverse('web:lot-detail', kwargs={'pk': self.lot.pk}))
        self.assertContains(response, 'Put on hold')
