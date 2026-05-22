"""Quality module views."""

from django.views.generic import DetailView, TemplateView

from erp_core.models import Vendor
from erp_core.web.list_params import list_params as table_list_params
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.quality import build_vendors_page_context
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


def _vendor_list_params(request) -> dict:
    p = table_list_params(request, default_sort='name')
    return {
        'approval_status': request.GET.get('approval', ''),
        'search': p['search'],
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


class QualityIndexView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/quality_index.html'
    nav_section = 'quality'


class QualityVendorsView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/quality_vendors.html'
    nav_section = 'quality'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_vendors_page_context(**_vendor_list_params(self.request)))
        return context


class VendorsTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/vendors_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _vendor_list_params(self.request)
        context.update(build_vendors_page_context(**params))
        enrich_table_partial_context(
            context, page_key='quality-vendors', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context


class VendorDetailView(SlurpLoginRequiredMixin, SlurpWebContextMixin, DetailView):
    model = Vendor
    template_name = 'erp_core/vendor_detail.html'
    context_object_name = 'vendor'
    nav_section = 'quality'
