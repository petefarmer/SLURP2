"""Sales write workflows (create/edit SO, customers, manual allocate)."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import TemplateView

from erp_core.models import (
    Customer,
    CustomerContact,
    Item,
    Lot,
    SalesOrder,
    SalesOrderItem,
    ShipToLocation,
)
from erp_core.views import CustomerViewSet, SalesOrderViewSet
from erp_core.web.drf_bridge import (
    call_viewset_action,
    call_viewset_create,
    call_viewset_update,
    response_error_message,
)
from erp_core.web.form_utils import (
    datetime_from_date_field,
    parse_sales_order_lines,
    post_bool,
    post_float,
    post_int,
)
from erp_core.web.sales import sales_order_customer_display
from erp_core.web.sales_allocate import build_fifo_allocate_payload
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


class SalesOrderFormMixin:
    """Shared form context for create and edit sales order views."""

    template_name = 'erp_core/workflows/sales_order_form.html'
    nav_section = 'sales'

    def _form_context(self, request, order):
        customers = Customer.objects.filter(is_active=True).order_by('name')
        ship_tos = []
        contacts = []
        if order and order.customer_id:
            ship_tos = ShipToLocation.objects.filter(customer_id=order.customer_id)
            contacts = CustomerContact.objects.filter(customer_id=order.customer_id)
        elif request.GET.get('customer_id'):
            cid = post_int(request.GET.get('customer_id'))
            ship_tos = ShipToLocation.objects.filter(customer_id=cid)
            contacts = CustomerContact.objects.filter(customer_id=cid)
        return {
            'nav_section': self.nav_section,
            'order': order,
            'customers': customers,
            'ship_tos': ship_tos,
            'contacts': contacts,
            'finished_items': Item.objects.filter(item_type='finished_good').order_by('sku')[:300],
            'is_edit': order is not None,
            'line_range': range(5),
        }


class SalesOrderCreateView(
    SlurpLoginRequiredMixin, SlurpWebContextMixin, SalesOrderFormMixin, View
):
    def get(self, request):
        return render(request, self.template_name, self._form_context(request, order=None))

    def post(self, request):
        lines = parse_sales_order_lines(request.POST)
        if not lines:
            messages.error(request, 'Add at least one line item with quantity.')
            return redirect('web:sales-order-create')
        payload = {
            'customer': post_int(request.POST.get('customer_id')),
            'customer_id': post_int(request.POST.get('customer_id')),
            'ship_to_location': post_int(request.POST.get('ship_to_location_id')),
            'contact': post_int(request.POST.get('contact_id')),
            'customer_name': (request.POST.get('customer_name') or '').strip(),
            'customer_reference_number': (request.POST.get('customer_reference_number') or '').strip(),
            'customer_address': (request.POST.get('customer_address') or '').strip(),
            'customer_city': (request.POST.get('customer_city') or '').strip(),
            'customer_state': (request.POST.get('customer_state') or '').strip(),
            'customer_zip': (request.POST.get('customer_zip') or '').strip(),
            'customer_country': (request.POST.get('customer_country') or '').strip() or 'USA',
            'customer_phone': (request.POST.get('customer_phone') or '').strip(),
            'expected_ship_date': request.POST.get('expected_ship_date') or None,
            'drop_ship': post_bool(request.POST.get('drop_ship')),
            'status': 'draft',
            'items': lines,
        }
        if request.user.is_staff and request.POST.get('order_date'):
            payload['order_date'] = datetime_from_date_field(request.POST.get('order_date'))
        response = call_viewset_create(SalesOrderViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:sales-order-create')
        so_num = response.data.get('so_number', '') if isinstance(response.data, dict) else ''
        pk = response.data.get('id') if isinstance(response.data, dict) else None
        messages.success(request, f'Created sales order {so_num}.')
        if pk:
            return redirect('web:sales-order-detail', pk=pk)
        return redirect('web:sales-orders')


class SalesOrderEditView(
    SlurpLoginRequiredMixin, SlurpWebContextMixin, SalesOrderFormMixin, View
):
    def get(self, request, pk):
        order = get_object_or_404(
            SalesOrder.objects.prefetch_related('items__item'),
            pk=pk,
        )
        if order.status not in ('draft',):
            messages.warning(request, 'Only draft orders can be edited here.')
        return render(request, self.template_name, self._form_context(request, order=order))

    def post(self, request, pk):
        order = get_object_or_404(SalesOrder, pk=pk)
        if order.status != 'draft':
            messages.error(request, 'Only draft orders can be edited.')
            return redirect('web:sales-order-detail', pk=pk)
        lines = parse_sales_order_lines(request.POST)
        payload = {
            'customer': post_int(request.POST.get('customer_id')),
            'ship_to_location': post_int(request.POST.get('ship_to_location_id')),
            'contact': post_int(request.POST.get('contact_id')),
            'customer_name': (request.POST.get('customer_name') or '').strip(),
            'customer_reference_number': (request.POST.get('customer_reference_number') or '').strip(),
            'customer_address': (request.POST.get('customer_address') or '').strip(),
            'customer_city': (request.POST.get('customer_city') or '').strip(),
            'customer_state': (request.POST.get('customer_state') or '').strip(),
            'customer_zip': (request.POST.get('customer_zip') or '').strip(),
            'customer_country': (request.POST.get('customer_country') or '').strip(),
            'customer_phone': (request.POST.get('customer_phone') or '').strip(),
            'expected_ship_date': request.POST.get('expected_ship_date') or None,
            'drop_ship': post_bool(request.POST.get('drop_ship')),
            'items': lines,
        }
        response = call_viewset_update(SalesOrderViewSet, request.user, pk, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:sales-order-edit', pk=pk)
        messages.success(request, f'Updated {order.so_number}.')
        return redirect('web:sales-order-detail', pk=pk)


class ManualAllocateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/manual_allocate.html'
    nav_section = 'sales'

    def get(self, request, pk):
        order = get_object_or_404(
            SalesOrder.objects.prefetch_related('items__item', 'items__allocated_lots__lot'),
            pk=pk,
        )
        line_lots = []
        for line in order.items.all():
            lots = (
                Lot.objects.filter(
                    item_id=line.item_id,
                    status__in=['accepted', 'on_hold'],
                    quantity_remaining__gt=0,
                )
                .select_related('item')
                .order_by('received_date')[:50]
            )
            line_lots.append((line, lots))
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'order': order,
            'customer_display': sales_order_customer_display(order),
            'line_lots': line_lots,
        })

    def post(self, request, pk):
        order = get_object_or_404(SalesOrder.objects.prefetch_related('items'), pk=pk)
        if post_bool(request.POST.get('use_fifo')):
            if order.drop_ship:
                payload = {'items': []}
            else:
                payload = build_fifo_allocate_payload(order)
            response = call_viewset_action(
                SalesOrderViewSet, 'allocate', request.user, pk=pk, data=payload
            )
        else:
            items_data = []
            for line in order.items.all():
                allocations = []
                prefix = f'line_{line.id}_'
                for lot in Lot.objects.filter(item_id=line.item_id)[:50]:
                    key = f'{prefix}lot_{lot.id}'
                    qty = post_float(request.POST.get(key))
                    if qty > 0:
                        allocations.append({'lot_id': lot.id, 'quantity': qty})
                items_data.append({
                    'item_id': line.item_id,
                    'is_distributed': False,
                    'allocations': allocations,
                })
            response = call_viewset_action(
                SalesOrderViewSet,
                'allocate',
                request.user,
                pk=pk,
                data={'items': items_data, 'allow_prerepack_allocation': post_bool(
                    request.POST.get('allow_prerepack')
                )},
            )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Allocations saved for {order.so_number}.')
        return redirect('web:sales-order-detail', pk=pk)


class CustomerCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/customer_form.html'
    nav_section = 'sales'

    def get(self, request):
        return render(request, self.template_name, {'nav_section': self.nav_section})

    def post(self, request):
        payload = {
            'name': (request.POST.get('name') or '').strip(),
            'customer_id': (request.POST.get('customer_id') or '').strip(),
            'email': (request.POST.get('email') or '').strip(),
            'phone': (request.POST.get('phone') or '').strip(),
            'payment_terms': (request.POST.get('payment_terms') or '').strip(),
            'is_active': post_bool(request.POST.get('is_active', 'on')),
        }
        response = call_viewset_create(CustomerViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:customer-create')
        messages.success(request, f"Created customer {payload['name']}.")
        return redirect('web:sales-customers')
