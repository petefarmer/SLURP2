"""Sales order workflow actions (issue, allocate, ship, cancel, revert)."""

from __future__ import annotations

import uuid

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View

from erp_core.models import SalesOrder
from erp_core.views import SalesOrderViewSet
from erp_core.web.drf_bridge import call_viewset_action, response_error_message
from erp_core.web.sales_allocate import build_fifo_allocate_payload
from erp_core.web.views import SlurpLoginRequiredMixin


def _redirect_detail(pk: int):
    return redirect(reverse('web:sales-order-detail', kwargs={'pk': pk}))


class SalesOrderIssueView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(SalesOrder, pk=pk)
        data = {}
        issue_date = (request.POST.get('issue_date') or '').strip()
        if issue_date:
            data['issue_date'] = issue_date
        response = call_viewset_action(SalesOrderViewSet, 'issue', request.user, pk=pk, data=data)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Order {order.so_number} issued.')
        return _redirect_detail(pk)


class SalesOrderAllocateFifoView(SlurpLoginRequiredMixin, View):
    """Auto-allocate FIFO from available lots (warehouse orders)."""

    def post(self, request, pk):
        order = get_object_or_404(SalesOrder.objects.prefetch_related('items__item'), pk=pk)
        if order.drop_ship:
            response = call_viewset_action(
                SalesOrderViewSet, 'allocate', request.user, pk=pk, data={'items': []}
            )
        else:
            payload = build_fifo_allocate_payload(order)
            response = call_viewset_action(
                SalesOrderViewSet, 'allocate', request.user, pk=pk, data=payload
            )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Allocations saved for {order.so_number}.')
        return _redirect_detail(pk)


class SalesOrderDropShipConfirmView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(SalesOrder, pk=pk)
        response = call_viewset_action(
            SalesOrderViewSet, 'allocate', request.user, pk=pk, data={'items': []}
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Drop ship confirmed for {order.so_number}.')
        return _redirect_detail(pk)


class SalesOrderShipView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(SalesOrder, pk=pk)
        ship_date = (request.POST.get('ship_date') or '').strip()
        carrier = (request.POST.get('carrier') or '').strip()
        tracking = (request.POST.get('tracking_number') or '').strip()
        try:
            pieces = max(1, int(request.POST.get('pieces') or '1'))
        except (TypeError, ValueError):
            pieces = 1

        dim_lines = [
            ln.strip()
            for ln in (request.POST.get('piece_dimensions') or '').splitlines()
            if ln.strip()
        ]
        weight_lines = [
            ln.strip()
            for ln in (request.POST.get('piece_weights') or '').splitlines()
            if ln.strip()
        ]
        while len(dim_lines) < pieces:
            dim_lines.append(dim_lines[-1] if dim_lines else 'See packing list')
        while len(weight_lines) < pieces:
            weight_lines.append(weight_lines[-1] if weight_lines else '0 lbs')
        dim_lines = dim_lines[:pieces]
        weight_lines = weight_lines[:pieces]

        items_payload = []
        for line in order.items.all():
            qty = float(line.quantity_allocated or 0) - float(line.quantity_shipped or 0)
            if qty > 1e-6:
                items_payload.append({'item_id': line.item_id, 'quantity': qty})

        data = {
            'ship_date': ship_date,
            'carrier': carrier,
            'tracking_number': tracking,
            'pieces': pieces,
            'piece_dimensions': dim_lines,
            'piece_weights': weight_lines,
            'items': items_payload,
        }
        idem_key = str(uuid.uuid4())
        response = call_viewset_action(
            SalesOrderViewSet,
            'ship',
            request.user,
            pk=pk,
            data=data,
            extra_headers={'X-Idempotency-Key': idem_key},
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Checkout completed for {order.so_number}.')
        return _redirect_detail(pk)


class SalesOrderCancelView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(SalesOrder, pk=pk)
        response = call_viewset_action(SalesOrderViewSet, 'cancel', request.user, pk=pk, data={})
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Order {order.so_number} cancelled.')
        return _redirect_detail(pk)


class SalesOrderRevertView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(SalesOrder, pk=pk)
        response = call_viewset_action(
            SalesOrderViewSet, 'revert_to_draft', request.user, pk=pk, data={}
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Order {order.so_number} reverted to draft.')
        return _redirect_detail(pk)
