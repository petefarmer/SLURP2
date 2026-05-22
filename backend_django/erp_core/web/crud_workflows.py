"""Generic create/delete web views for table-backed models."""

from __future__ import annotations

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from erp_core.models import Account, Customer, Item
from erp_core.views import (
    BankReconciliationViewSet,
    CostMasterViewSet,
    CustomerForecastViewSet,
    CustomerPricingViewSet,
    CustomerViewSet,
    FiscalPeriodViewSet,
    InvoiceViewSet,
    ItemViewSet,
    VendorViewSet,
)
from erp_core.web.drf_bridge import (
    call_viewset_create,
    call_viewset_destroy,
    response_error_message,
)
from erp_core.web.form_utils import datetime_from_date_field, post_float, post_int
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


class _DeleteView(SlurpLoginRequiredMixin, View):
    viewset_class = None
    redirect_url_name = ''

    def post(self, request, pk):
        response = call_viewset_destroy(self.viewset_class, request.user, pk)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, 'Deleted.')
        return redirect(self.redirect_url_name)


class ItemDeleteView(_DeleteView):
    viewset_class = ItemViewSet
    redirect_url_name = 'web:inventory-items'


class CustomerDeleteView(_DeleteView):
    viewset_class = CustomerViewSet
    redirect_url_name = 'web:sales-customers'


class VendorDeleteView(_DeleteView):
    viewset_class = VendorViewSet
    redirect_url_name = 'web:quality-vendors'


class FiscalPeriodDeleteView(_DeleteView):
    viewset_class = FiscalPeriodViewSet
    redirect_url_name = 'web:finance-fiscal-periods'


class BankReconciliationDeleteView(_DeleteView):
    viewset_class = BankReconciliationViewSet
    redirect_url_name = 'web:finance-bank-reconciliation'


class CostMasterDeleteView(_DeleteView):
    viewset_class = CostMasterViewSet
    redirect_url_name = 'web:finance-cost-master'


class CustomerPricingDeleteView(_DeleteView):
    viewset_class = CustomerPricingViewSet
    redirect_url_name = 'web:finance-pricing'


class CustomerForecastDeleteView(_DeleteView):
    viewset_class = CustomerForecastViewSet
    redirect_url_name = 'web:finance-pl-proforma'


class InvoiceDeleteView(_DeleteView):
    viewset_class = InvoiceViewSet
    redirect_url_name = 'web:finance-invoices'


class _SimpleCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/simple_record_form.html'
    nav_section = 'finance'
    page_title = 'New record'
    cancel_url_name = ''
    success_redirect_url_name = ''
    viewset_class = None

    def get_context(self, request):
        return {
            'nav_section': self.nav_section,
            'page_title': self.page_title,
            'cancel_href': reverse(self.cancel_url_name),
            'fields': self.form_fields(request),
        }

    def form_fields(self, request):  # noqa: ARG002
        return []

    def build_payload(self, request) -> dict:
        raise NotImplementedError

    def get(self, request):
        return render(request, self.template_name, self.get_context(request))

    def post(self, request):
        payload = self.build_payload(request)
        response = call_viewset_create(self.viewset_class, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect(request.path)
        messages.success(request, 'Created.')
        return redirect(self.success_redirect_url_name)


class FiscalPeriodCreateView(_SimpleCreateView):
    page_title = 'New fiscal period'
    cancel_url_name = 'web:finance-fiscal-periods'
    success_redirect_url_name = 'web:finance-fiscal-periods'
    viewset_class = FiscalPeriodViewSet

    def form_fields(self, request):
        return [
            {'name': 'period_name', 'label': 'Period name', 'type': 'text', 'required': True},
            {'name': 'start_date', 'label': 'Start date', 'type': 'date', 'required': True},
            {'name': 'end_date', 'label': 'End date', 'type': 'date', 'required': True},
            {'name': 'notes', 'label': 'Notes', 'type': 'textarea'},
        ]

    def build_payload(self, request):
        return {
            'period_name': (request.POST.get('period_name') or '').strip(),
            'start_date': (request.POST.get('start_date') or '').strip(),
            'end_date': (request.POST.get('end_date') or '').strip(),
            'notes': (request.POST.get('notes') or '').strip(),
            'is_closed': False,
        }


class BankReconciliationCreateView(_SimpleCreateView):
    page_title = 'New bank reconciliation'
    cancel_url_name = 'web:finance-bank-reconciliation'
    success_redirect_url_name = 'web:finance-bank-reconciliation'
    viewset_class = BankReconciliationViewSet

    def form_fields(self, request):
        accounts = Account.objects.filter(is_active=True).order_by('account_number')
        return [
            {
                'name': 'account',
                'label': 'Bank account',
                'type': 'select',
                'required': True,
                'options': [(a.pk, f'{a.account_number} — {a.name}') for a in accounts],
            },
            {'name': 'statement_date', 'label': 'Statement date', 'type': 'date', 'required': True},
            {'name': 'statement_balance', 'label': 'Statement balance', 'type': 'number', 'required': True},
            {'name': 'notes', 'label': 'Notes', 'type': 'textarea'},
        ]

    def build_payload(self, request):
        return {
            'account': post_int(request.POST.get('account')),
            'statement_date': (request.POST.get('statement_date') or '').strip(),
            'statement_balance': post_float(request.POST.get('statement_balance')),
            'notes': (request.POST.get('notes') or '').strip(),
        }


class CostMasterCreateView(_SimpleCreateView):
    page_title = 'New cost master row'
    cancel_url_name = 'web:finance-cost-master'
    success_redirect_url_name = 'web:finance-cost-master'
    viewset_class = CostMasterViewSet

    def form_fields(self, request):
        return [
            {'name': 'vendor_material', 'label': 'Vendor material', 'type': 'text', 'required': True},
            {'name': 'wwi_product_code', 'label': 'WWI product code', 'type': 'text'},
            {'name': 'vendor', 'label': 'Vendor', 'type': 'text'},
            {'name': 'price_per_kg', 'label': 'Price per kg', 'type': 'number'},
            {'name': 'price_per_lb', 'label': 'Price per lb', 'type': 'number'},
        ]

    def build_payload(self, request):
        return {
            'vendor_material': (request.POST.get('vendor_material') or '').strip(),
            'wwi_product_code': (request.POST.get('wwi_product_code') or '').strip() or None,
            'vendor': (request.POST.get('vendor') or '').strip() or None,
            'price_per_kg': post_float(request.POST.get('price_per_kg')) or None,
            'price_per_lb': post_float(request.POST.get('price_per_lb')) or None,
        }


class CustomerPricingCreateView(_SimpleCreateView):
    page_title = 'New customer pricing'
    cancel_url_name = 'web:finance-pricing'
    success_redirect_url_name = 'web:finance-pricing'
    viewset_class = CustomerPricingViewSet

    def form_fields(self, request):
        customers = Customer.objects.filter(is_active=True).order_by('name')[:500]
        items = Item.objects.filter(item_type='finished_good').order_by('sku')[:500]
        return [
            {
                'name': 'customer',
                'label': 'Customer',
                'type': 'select',
                'required': True,
                'options': [(c.pk, c.name) for c in customers],
            },
            {
                'name': 'item',
                'label': 'Item',
                'type': 'select',
                'required': True,
                'options': [(i.pk, i.sku) for i in items],
            },
            {'name': 'unit_price', 'label': 'Unit price', 'type': 'number', 'required': True},
            {'name': 'effective_date', 'label': 'Effective date', 'type': 'date', 'required': True},
            {'name': 'notes', 'label': 'Notes', 'type': 'textarea'},
        ]

    def build_payload(self, request):
        return {
            'customer': post_int(request.POST.get('customer')),
            'item': post_int(request.POST.get('item')),
            'unit_price': post_float(request.POST.get('unit_price')),
            'effective_date': (request.POST.get('effective_date') or '').strip(),
            'is_active': True,
            'notes': (request.POST.get('notes') or '').strip(),
        }


class CustomerForecastCreateView(_SimpleCreateView):
    page_title = 'New forecast'
    cancel_url_name = 'web:finance-pl-proforma'
    success_redirect_url_name = 'web:finance-pl-proforma'
    viewset_class = CustomerForecastViewSet

    def form_fields(self, request):
        customers = Customer.objects.filter(is_active=True).order_by('name')[:500]
        items = Item.objects.filter(item_type='finished_good').order_by('sku')[:500]
        return [
            {
                'name': 'customer',
                'label': 'Customer',
                'type': 'select',
                'required': True,
                'options': [(c.pk, c.name) for c in customers],
            },
            {
                'name': 'item',
                'label': 'Item',
                'type': 'select',
                'required': True,
                'options': [(i.pk, i.sku) for i in items],
            },
            {'name': 'forecast_period', 'label': 'Period (e.g. 2026-Q1)', 'type': 'text', 'required': True},
            {'name': 'forecast_quantity', 'label': 'Quantity', 'type': 'number', 'required': True},
            {'name': 'notes', 'label': 'Notes', 'type': 'textarea'},
        ]

    def build_payload(self, request):
        return {
            'customer': post_int(request.POST.get('customer')),
            'item': post_int(request.POST.get('item')),
            'forecast_period': (request.POST.get('forecast_period') or '').strip(),
            'forecast_quantity': post_float(request.POST.get('forecast_quantity')),
            'notes': (request.POST.get('notes') or '').strip(),
        }


class InvoiceCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    """Minimal draft invoice create (header fields)."""

    template_name = 'erp_core/workflows/invoice_create.html'
    nav_section = 'finance'

    def get(self, request):
        customers = Customer.objects.filter(is_active=True).order_by('name')[:500]
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'customers': customers,
        })

    def post(self, request):
        payload = {
            'customer': post_int(request.POST.get('customer_id')),
            'customer_vendor_name': (request.POST.get('customer_vendor_name') or '').strip(),
            'invoice_date': datetime_from_date_field(request.POST.get('invoice_date')),
            'due_date': datetime_from_date_field(request.POST.get('due_date')),
            'status': 'draft',
            'notes': (request.POST.get('notes') or '').strip(),
            'line_items': [],
        }
        response = call_viewset_create(InvoiceViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:invoice-create')
        inv_id = response.data.get('id') if isinstance(response.data, dict) else None
        if inv_id:
            messages.success(request, 'Draft invoice created.')
            return redirect('web:invoice-detail', pk=inv_id)
        messages.success(request, 'Draft invoice created.')
        return redirect('web:finance-invoices')
