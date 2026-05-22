"""Class-based views for the Django + HTMX web UI (Phase 1)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.generic import TemplateView

from erp_core.models import Item
from erp_core.web.dashboard_data import build_home_dashboard_snapshot
from erp_core.web.list_params import list_params
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.table_sort import apply_model_sort
from erp_core.web.user_context import ensure_user_profile, get_role_for_user

ITEM_SORT_FIELDS = {
    'sku': 'sku',
    'name': 'name',
    'item_type': 'item_type',
    'vendor': 'vendor',
    'unit_of_measure': 'unit_of_measure',
}

ITEMS_PAGE_SIZE = 25


class SlurpLoginRequiredMixin(LoginRequiredMixin):
    login_url = '/login/'


class SlurpWebContextMixin:
    """Attach ERP role and nav section to template context."""

    nav_section = ''

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            ensure_user_profile(user)
        context['erp_role'] = get_role_for_user(user)
        # nav_section / sidebar come from slurp_web context processor (path-based).
        if self.nav_section:
            context['nav_section'] = self.nav_section
        return context


class SlurpLoginView(LoginView):
    template_name = 'erp_core/login.html'
    redirect_authenticated_user = True


class SlurpLogoutView(LogoutView):
    next_page = '/login/'


class DashboardView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/dashboard.html'
    nav_section = 'dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_home_dashboard_snapshot())
        return context


class ModulePlaceholderView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/module_placeholder.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['module_title'] = self.module_title
        context['module_blurb'] = self.module_blurb
        return context


class FinancePlaceholderView(ModulePlaceholderView):
    nav_section = 'finance'
    module_title = 'Finance'
    module_blurb = 'Accounts, invoices, and reporting — coming in a later phase.'


class ProductionPlaceholderView(ModulePlaceholderView):
    nav_section = 'production'
    module_title = 'Production'
    module_blurb = 'Batch tickets and production workflows — coming in a later phase.'


class QualityPlaceholderView(ModulePlaceholderView):
    nav_section = 'quality'
    module_title = 'Quality'
    module_blurb = 'Vendors, formulas, and COA — coming in a later phase.'


class SalesPlaceholderView(ModulePlaceholderView):
    nav_section = 'sales'
    module_title = 'Sales'
    module_blurb = 'Customers, orders, and CRM — coming in a later phase.'


class InventoryItemsView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/inventory_items.html'
    nav_section = 'inventory'


def build_items_page_context(
    query: str,
    page_number: str | int,
    *,
    sort_key: str = 'sku',
    sort_dir: str = 'asc',
):
    """Build queryset + pagination context for the items HTMX partial."""
    qs = Item.objects.all()
    q = (query or '').strip()
    if q:
        qs = qs.filter(
            Q(sku__icontains=q)
            | Q(name__icontains=q)
            | Q(vendor__icontains=q)
            | Q(vendor_item_number__icontains=q)
        )
    qs = apply_model_sort(qs, sort_key, sort_dir, ITEM_SORT_FIELDS, default_order=('sku', 'vendor'))
    paginator = Paginator(qs, ITEMS_PAGE_SIZE)
    try:
        page_num = int(page_number)
    except (TypeError, ValueError):
        page_num = 1
    page = paginator.get_page(page_num)
    return {
        'page': page,
        'paginator': paginator,
        'search_query': q,
        'sort_key': sort_key,
        'sort_dir': sort_dir,
    }


class ItemsTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    """HTMX partial: searchable, paginated items table."""

    template_name = 'erp_core/partials/items_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = list_params(self.request, default_sort='sku')
        context.update(
            build_items_page_context(
                params['search'],
                params['page_number'],
                sort_key=params['sort_key'],
                sort_dir=params['sort_dir'],
            )
        )
        enrich_table_partial_context(
            context,
            page_key='inventory-items',
            sort_key=params['sort_key'],
            sort_dir=params['sort_dir'],
        )
        return context
