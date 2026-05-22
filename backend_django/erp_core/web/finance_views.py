"""Finance module views (invoices) for Django + HTMX web UI."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView, TemplateView

from erp_core.models import Invoice
from erp_core.web.finance_ar_ap import build_ap_page_context, build_ar_page_context
from erp_core.web.invoices import (
    build_invoices_page_context,
    compute_aging_report,
    get_customer_display_name,
    get_payment_terms_display,
    get_tracking_display,
    status_display,
    validate_status_change,
)
from erp_core.web.list_params import list_params
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


def _invoice_list_get_params(request) -> dict:
    """Read list filters from GET; HTMX status POST includes the filter form."""
    source = request.GET
    if request.method == 'POST':
        source = request.POST
    return {
        'status': source.get('status', ''),
        'search': source.get('q', ''),
        'sort_key': source.get('sort', 'invoice_date'),
        'sort_dir': source.get('dir', 'desc'),
        'page_number': source.get('page', 1),
    }


class FinanceIndexView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    """Finance landing — links to invoices and future AR/AP screens."""

    template_name = 'erp_core/finance_index.html'
    nav_section = 'finance'


class FinanceInvoicesView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_invoices.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _invoice_list_get_params(self.request)
        context.update(build_invoices_page_context(**params))
        context['show_aging'] = self.request.GET.get('aging') == '1'
        if context['show_aging']:
            context['aging'] = compute_aging_report()
        return context


class InvoicesTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/invoices_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _invoice_list_get_params(self.request)
        context.update(build_invoices_page_context(**params))
        enrich_table_partial_context(
            context,
            page_key='finance-invoices',
            sort_key=params['sort_key'],
            sort_dir=params['sort_dir'],
        )
        context['table_url_name'] = 'web:finance-invoices-table'
        context['table_container_id'] = 'invoices-table-container'
        context['table_filters_form_id'] = 'invoices-filters'
        return context


class InvoicesAgingPartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/invoices_aging.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['aging'] = compute_aging_report()
        return context


class InvoiceDetailView(SlurpLoginRequiredMixin, SlurpWebContextMixin, DetailView):
    model = Invoice
    template_name = 'erp_core/invoice_detail.html'
    context_object_name = 'invoice'
    nav_section = 'finance'

    def get_queryset(self):
        from erp_core.web.invoices import base_invoice_queryset

        return base_invoice_queryset()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        inv = context['invoice']
        context['customer_display'] = get_customer_display_name(inv)
        context['payment_terms_display'] = get_payment_terms_display(inv)
        context['tracking_display'] = get_tracking_display(inv)
        context['status_display'] = status_display(inv.status)
        context['pdf_url'] = reverse('web:invoice-pdf', kwargs={'pk': inv.pk})
        context['status_choices'] = Invoice.STATUS_CHOICES
        return context


class InvoicePdfRedirectView(SlurpLoginRequiredMixin, View):
    """Redirect to existing DRF PDF endpoint (session auth)."""

    def get(self, request, pk):
        return redirect(f'/api/invoices/{pk}/pdf/')


class InvoiceStatusUpdateView(SlurpLoginRequiredMixin, View):
    """POST: update invoice status (HTMX swaps table partial)."""

    def post(self, request, pk):
        invoice = get_object_or_404(
            Invoice.objects.select_related('sales_order'),
            pk=pk,
        )
        new_status = (request.POST.get('new_status') or '').strip()
        error = validate_status_change(invoice, new_status)
        if error:
            messages.error(request, error)
        else:
            invoice.status = new_status
            invoice.save(update_fields=['status', 'updated_at'])
            messages.success(
                request,
                f'Invoice {invoice.invoice_number} set to {status_display(new_status)}.',
            )

        if request.headers.get('HX-Request'):
            params = _invoice_list_get_params(request)
            ctx = build_invoices_page_context(**params)
            return render(request, 'erp_core/partials/invoices_table.html', ctx)

        return redirect(reverse('web:finance-invoices'))


def _ar_ap_list_params(request, *, default_sort: str = 'due_date') -> dict:
    p = list_params(request, default_sort=default_sort, include_status=True)
    return {
        'status': p.get('status', ''),
        'search': p['search'],
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


class FinanceReceivableView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_receivable.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_ar_page_context(**_ar_ap_list_params(self.request)))
        return context


class ReceivableTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/receivable_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _ar_ap_list_params(self.request)
        context.update(build_ar_page_context(**params))
        enrich_table_partial_context(
            context, page_key='finance-receivable', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context


class FinancePayableView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_payable.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_ap_page_context(**_ar_ap_list_params(self.request)))
        return context


class PayableTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/payable_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _ar_ap_list_params(self.request)
        context.update(build_ap_page_context(**params))
        enrich_table_partial_context(
            context, page_key='finance-payable', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context
