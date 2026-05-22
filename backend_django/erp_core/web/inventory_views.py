"""Inventory module views (lots)."""

from django.views.generic import DetailView, TemplateView

from erp_core.models import Lot
from erp_core.web.inventory_lots import build_lots_page_context
from erp_core.web.list_params import list_params
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


def _lot_list_params(request) -> dict:
    p = list_params(request, default_sort='received_date', default_dir='desc')
    return {
        'search': p['search'],
        'status': request.GET.get('status', ''),
        'on_hand_only': request.GET.get('on_hand', '') in ('1', 'true', 'yes'),
        'show_all_depleted': request.GET.get('depleted', '') in ('1', 'true', 'yes'),
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


class InventoryHubView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/inventory_index.html'
    nav_section = 'inventory'


class InventoryLotsView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/inventory_lots.html'
    nav_section = 'inventory'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_lots_page_context(**_lot_list_params(self.request)))
        return context


class LotsTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/lots_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _lot_list_params(self.request)
        context.update(build_lots_page_context(**params))
        enrich_table_partial_context(
            context, page_key='inventory-lots', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context


class LotDetailView(SlurpLoginRequiredMixin, SlurpWebContextMixin, DetailView):
    model = Lot
    template_name = 'erp_core/lot_detail.html'
    context_object_name = 'lot'
    nav_section = 'inventory'

    def get_queryset(self):
        return Lot.objects.select_related('item', 'pack_size')

    def get_context_data(self, **kwargs):
        from erp_core.lot_display_quantities import compute_lot_quantity_breakdown

        context = super().get_context_data(**kwargs)
        context['qty_breakdown'] = compute_lot_quantity_breakdown(context['lot'])
        return context
