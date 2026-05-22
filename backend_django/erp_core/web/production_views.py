"""Production module views."""

from django.views.generic import DetailView, TemplateView

from erp_core.models import ProductionBatch
from erp_core.web.list_params import list_params as table_list_params
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.production import build_batches_page_context
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


def _batch_list_params(request) -> dict:
    p = table_list_params(request, default_sort='production_date', default_dir='desc')
    return {
        'bucket': request.GET.get('bucket', ''),
        'search': p['search'],
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


class ProductionIndexView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/production_index.html'
    nav_section = 'production'


class ProductionBatchesView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/production_batches.html'
    nav_section = 'production'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_batches_page_context(**_batch_list_params(self.request)))
        return context


class BatchesTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/batches_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _batch_list_params(self.request)
        context.update(build_batches_page_context(**params))
        enrich_table_partial_context(
            context, page_key='production-batches', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context


class BatchDetailView(SlurpLoginRequiredMixin, SlurpWebContextMixin, DetailView):
    model = ProductionBatch
    template_name = 'erp_core/batch_detail.html'
    context_object_name = 'batch'
    nav_section = 'production'

    def get_queryset(self):
        return ProductionBatch.objects.select_related('finished_good_item', 'campaign')
