"""Inventory write workflows (check-in, PO, items, reverse, etc.)."""

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from erp_core.models import Item, Lot, PurchaseOrder, PurchaseOrderItem, Vendor
from erp_core.views import ItemViewSet, LotViewSet, PurchaseOrderViewSet
from erp_core.web.drf_bridge import (
    call_viewset_action,
    call_viewset_create,
    call_viewset_list_action,
    response_error_message,
)
from erp_core.web.form_utils import (
    datetime_from_date_field,
    parse_po_lines,
    post_bool,
    post_float,
    post_int,
)
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


class CheckInForm(forms.Form):
    item_id = forms.ModelChoiceField(
        queryset=Item.objects.none(),
        label='Product',
    )
    po_number = forms.CharField(required=False, label='PO number')
    quantity = forms.FloatField(min_value=0.0001, label='Quantity received')
    received_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='Received date',
    )
    expiration_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    manufacture_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    vendor_lot_number = forms.CharField(required=False, label='Vendor lot #')
    lot_number = forms.CharField(required=False, label='Internal lot # (staff only)')
    status = forms.ChoiceField(choices=Lot.STATUS_CHOICES, initial='accepted')
    short_reason = forms.CharField(required=False)
    carrier = forms.CharField(required=False)
    freight_actual = forms.FloatField(required=False, label='Freight')
    initials = forms.CharField(required=False, max_length=32)
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2}))
    coa = forms.BooleanField(required=False, label='COA received')
    prod_free_pests = forms.BooleanField(required=False, label='Product free of pests')
    carrier_free_pests = forms.BooleanField(required=False, label='Carrier free of pests')
    shipment_accepted = forms.BooleanField(required=False, label='Shipment accepted')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['item_id'].queryset = (
            Item.objects.filter(
                Q(on_order__gt=0) | Q(item_type='raw_material')
            )
            .exclude(item_type='finished_good')
            .order_by('sku', 'vendor')[:500]
        )


def _checkin_items_queryset():
    return (
        Item.objects.filter(Q(on_order__gt=0))
        .exclude(item_type='finished_good')
        .order_by('sku', 'vendor')
    )


class CheckInView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/check_in.html'
    nav_section = 'inventory'

    def get(self, request):
        form = CheckInForm(initial={'received_date': timezone_now_date()})
        return render(request, self.template_name, self._ctx(request, form))

    def post(self, request):
        form = CheckInForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, self._ctx(request, form))
        item = form.cleaned_data['item_id']
        payload = {
            'item_id': item.id,
            'quantity': form.cleaned_data['quantity'],
            'received_date': datetime_from_date_field(form.cleaned_data['received_date'].isoformat()),
            'status': form.cleaned_data['status'],
            'po_number': (form.cleaned_data.get('po_number') or '').strip(),
            'vendor_lot_number': (form.cleaned_data.get('vendor_lot_number') or '').strip(),
            'short_reason': form.cleaned_data.get('short_reason') or '',
            'carrier': form.cleaned_data.get('carrier') or '',
            'freight_actual': form.cleaned_data.get('freight_actual'),
            'initials': form.cleaned_data.get('initials') or '',
            'notes': form.cleaned_data.get('notes') or '',
            'coa': form.cleaned_data['coa'],
            'prod_free_pests': form.cleaned_data['prod_free_pests'],
            'carrier_free_pests': form.cleaned_data['carrier_free_pests'],
            'shipment_accepted': form.cleaned_data['shipment_accepted'],
        }
        if form.cleaned_data.get('expiration_date'):
            payload['expiration_date'] = f"{form.cleaned_data['expiration_date'].isoformat()}T12:00:00"
        if form.cleaned_data.get('manufacture_date'):
            payload['manufacture_date'] = f"{form.cleaned_data['manufacture_date'].isoformat()}T12:00:00"
        if request.user.is_staff and (form.cleaned_data.get('lot_number') or '').strip():
            payload['lot_number'] = form.cleaned_data['lot_number'].strip()
        response = call_viewset_create(LotViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return render(request, self.template_name, self._ctx(request, form))
        lot_num = ''
        if isinstance(response.data, dict):
            lot_num = response.data.get('lot_number', '')
        messages.success(request, f'Checked in lot {lot_num or "(created)"}.')
        return redirect('web:inventory-lots')

    def _ctx(self, request, form):
        return {
            'nav_section': self.nav_section,
            'form': form,
            'issued_pos': PurchaseOrder.objects.filter(status='issued').order_by('-created_at')[:100],
            'erp_role': getattr(request, 'erp_role', None),
        }


def timezone_now_date():
    from django.utils import timezone
    return timezone.localdate()


class ReverseCheckInView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/reverse_check_in.html'
    nav_section = 'inventory'

    def get(self, request):
        return render(request, self.template_name, {'nav_section': self.nav_section})

    def post(self, request):
        lot_number = (request.POST.get('lot_number') or '').strip()
        po_number = (request.POST.get('po_number') or '').strip()
        if po_number:
            response = call_viewset_action(
                LotViewSet,
                'bulk_reverse_check_in',
                request.user,
                data={'po_number': po_number},
            )
        elif lot_number:
            lot = Lot.objects.filter(lot_number=lot_number).first()
            if not lot:
                messages.error(request, f'Lot {lot_number} not found.')
                return redirect('web:reverse-check-in')
            response = call_viewset_action(
                LotViewSet,
                'reverse_check_in',
                request.user,
                pk=lot.pk,
                data={},
            )
        else:
            messages.error(request, 'Enter a lot number or PO number.')
            return redirect('web:reverse-check-in')
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, 'Check-in reversed.')
        return redirect('web:inventory-lots')


class IndirectCheckoutView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/indirect_checkout.html'
    nav_section = 'inventory'

    def get(self, request):
        lots = Lot.objects.filter(
            quantity_remaining__gt=0,
            item__item_type='indirect_material',
        ).select_related('item')[:200]
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'lots': lots,
        })

    def post(self, request):
        lot_id = post_int(request.POST.get('lot_id'))
        quantity = post_float(request.POST.get('quantity'))
        if not lot_id or quantity <= 0:
            messages.error(request, 'Select a lot and quantity.')
            return redirect('web:indirect-checkout')
        response = call_viewset_action(
            LotViewSet,
            'checkout_indirect_material',
            request.user,
            pk=lot_id,
            data={
                'quantity': quantity,
                'notes': (request.POST.get('notes') or '').strip(),
                'reference_number': (request.POST.get('reference_number') or '').strip(),
            },
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, 'Indirect material checked out.')
        return redirect('web:inventory-lots')


class InventoryTableView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/workflows/inventory_table.html'
    nav_section = 'inventory'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        table = self.request.GET.get('table', 'raw_material')
        response = call_viewset_list_action(
            LotViewSet,
            'inventory_details',
            self.request.user,
            query_params={'inventory_table': table},
        )
        ctx['inventory_table'] = table
        ctx['rows'] = response.data if response.status_code == 200 else []
        if response.status_code >= 400:
            ctx['load_error'] = response_error_message(response)
        return ctx


class PurchaseOrdersListView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/workflows/purchase_orders.html'
    nav_section = 'inventory'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        status = self.request.GET.get('status', '')
        qs = PurchaseOrder.objects.prefetch_related('items__item').order_by('-created_at')
        if status:
            qs = qs.filter(status=status)
        ctx['orders'] = qs[:200]
        ctx['status_filter'] = status
        return ctx


class PurchaseOrderCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/purchase_order_create.html'
    nav_section = 'inventory'

    def get(self, request):
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'vendors': Vendor.objects.filter(approval_status='approved').order_by('name'),
            'items': Item.objects.exclude(item_type='finished_good').order_by('sku')[:300],
            'po_line_range': range(3),
        })

    def post(self, request):
        lines = parse_po_lines(request.POST)
        if not lines:
            messages.error(request, 'Add at least one line item.')
            return redirect('web:po-create')
        payload = {
            'vendor_id': post_int(request.POST.get('vendor_id')),
            'po_type': 'vendor',
            'status': 'draft',
            'expected_delivery_date': (request.POST.get('expected_delivery_date') or '').strip() or None,
            'notes': (request.POST.get('notes') or '').strip(),
            'items': lines,
        }
        response = call_viewset_create(PurchaseOrderViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:po-create')
        po_num = response.data.get('po_number', '') if isinstance(response.data, dict) else ''
        messages.success(request, f'Created PO {po_num}.')
        return redirect('web:purchase-orders')


class PurchaseOrderIssueView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        po = get_object_or_404(PurchaseOrder, pk=pk)
        response = call_viewset_action(
            PurchaseOrderViewSet,
            'issue',
            request.user,
            pk=pk,
            data={'issue_date': request.POST.get('issue_date') or None},
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'PO {po.po_number} issued.')
        return redirect('web:purchase-orders')


class ItemCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/item_form.html'
    nav_section = 'inventory'

    def get(self, request):
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'item': None,
        })

    def post(self, request):
        payload = {
            'sku': (request.POST.get('sku') or '').strip(),
            'name': (request.POST.get('name') or '').strip(),
            'item_type': request.POST.get('item_type') or 'raw_material',
            'unit_of_measure': request.POST.get('unit_of_measure') or 'lbs',
            'vendor': (request.POST.get('vendor') or '').strip(),
            'vendor_item_number': (request.POST.get('vendor_item_number') or '').strip(),
        }
        response = call_viewset_create(ItemViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:item-create')
        messages.success(request, f"Created item {payload['sku']}.")
        return redirect('web:inventory-items')
