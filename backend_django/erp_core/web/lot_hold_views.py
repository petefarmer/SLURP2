"""Lot hold and release-from-hold workflows."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from erp_core.lot_display_quantities import compute_lot_quantity_breakdown
from erp_core.models import Lot
from erp_core.views import LotViewSet
from erp_core.web.drf_bridge import (
    call_viewset_action,
    call_viewset_detail_get_action,
    response_error_message,
)
from erp_core.web.form_utils import post_float
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


def parse_coa_release_post(post, template_line_ids: list[int]) -> dict:
    line_results = []
    for line_id in template_line_ids:
        text = (post.get(f'coa_line_{line_id}_result') or '').strip()
        if text:
            line_results.append({'item_line_id': line_id, 'result_text': text})
    coa: dict = {'line_results': line_results}
    qc_raw = post.get('coa_qc_result_value')
    if qc_raw is not None and str(qc_raw).strip() != '':
        coa['qc_result_value'] = qc_raw
    return coa


def _coa_preview(user, lot: Lot, release_qty: float) -> dict | None:
    response = call_viewset_detail_get_action(
        LotViewSet,
        'coa_release_preview',
        user,
        lot.pk,
        query_params={'release_qty': str(release_qty)},
    )
    if response.status_code >= 400:
        return None
    return response.data if isinstance(response.data, dict) else {}


class LotPutOnHoldView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/lot_put_on_hold.html'
    nav_section = 'inventory'

    def get(self, request, pk):
        lot = get_object_or_404(Lot.objects.select_related('item'), pk=pk)
        breakdown = compute_lot_quantity_breakdown(lot)
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'lot': lot,
            'qty_breakdown': breakdown,
            'available': breakdown['quantity_available_for_use'],
        })

    def post(self, request, pk):
        lot = get_object_or_404(Lot.objects.select_related('item'), pk=pk)
        quantity = post_float(request.POST.get('quantity'))
        if quantity <= 0:
            messages.error(request, 'Enter a positive quantity.')
            return redirect('web:lot-put-on-hold', pk=pk)
        response = call_viewset_action(
            LotViewSet,
            'put_on_hold',
            request.user,
            pk=pk,
            data={'quantity': quantity},
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:lot-put-on-hold', pk=pk)
        messages.success(request, f'Put {quantity} on hold for lot {lot.lot_number}.')
        return redirect('web:lot-detail', pk=pk)


class LotReleaseFromHoldView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/lot_release_from_hold.html'
    nav_section = 'inventory'

    def get(self, request, pk):
        lot = get_object_or_404(Lot.objects.select_related('item'), pk=pk)
        breakdown = compute_lot_quantity_breakdown(lot)
        on_hold = breakdown['quantity_on_hold']
        if on_hold <= 0:
            messages.info(request, 'This lot has no quantity on hold.')
            return redirect('web:lot-detail', pk=pk)
        preview = _coa_preview(request.user, lot, on_hold) or {}
        template_lines = preview.get('template_lines') or []
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'lot': lot,
            'qty_breakdown': breakdown,
            'on_hold': on_hold,
            'coa_required_on_full_release': preview.get('coa_required', False),
            'template_lines': template_lines,
            'formula_qc': preview.get('formula_qc'),
        })

    def post(self, request, pk):
        lot = get_object_or_404(Lot.objects.select_related('item'), pk=pk)
        breakdown = compute_lot_quantity_breakdown(lot)
        on_hold = breakdown['quantity_on_hold']
        quantity = post_float(request.POST.get('quantity'))
        if quantity <= 0:
            messages.error(request, 'Enter a positive quantity.')
            return redirect('web:lot-release-from-hold', pk=pk)
        if quantity > on_hold:
            messages.error(request, f'Only {on_hold} is on hold.')
            return redirect('web:lot-release-from-hold', pk=pk)

        payload: dict = {'quantity': quantity}
        preview = _coa_preview(request.user, lot, quantity) or {}
        if preview.get('coa_required'):
            line_ids = [
                int(line['id'])
                for line in (preview.get('template_lines') or [])
                if line.get('id') is not None
            ]
            payload['coa'] = parse_coa_release_post(request.POST, line_ids)

        response = call_viewset_action(
            LotViewSet,
            'release_from_hold',
            request.user,
            pk=pk,
            data=payload,
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:lot-release-from-hold', pk=pk)
        messages.success(request, f'Released {quantity} from hold for lot {lot.lot_number}.')
        return redirect('web:lot-detail', pk=pk)
