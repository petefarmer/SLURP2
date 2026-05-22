"""Finance list page helpers (ORM queries + pagination)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from django.db.models import Q, Sum
from django.utils import timezone

from erp_core.models import (
    BankReconciliation,
    CostMaster,
    CustomerForecast,
    CustomerPricing,
    FiscalPeriod,
    GeneralLedgerEntry,
    JournalEntry,
)
from erp_core.web.finance_ar_ap import mark_ap_overdue, mark_ar_overdue
from erp_core.web.list_params import list_params
from erp_core.web.pagination import DEFAULT_PAGE_SIZE, paginate_queryset
from erp_core.web.table_sort import apply_model_sort

JE_SORT = {'entry_number': 'entry_number', 'entry_date': 'entry_date', 'status': 'status', 'description': 'description'}
GL_SORT = {
    'entry_date': 'entry_date',
    'je': 'journal_entry__entry_number',
    'account': 'account__account_number',
    'dc': 'debit_credit',
    'description': 'description',
    'debit': 'amount',
    'reference': 'reference_number',
}
FP_SORT = {'period': 'period_name', 'start': 'start_date', 'end': 'end_date', 'closed': 'is_closed'}
BR_SORT = {'statement_date': 'statement_date', 'balance': 'statement_balance', 'account': 'account__account_number'}
PRICING_SORT = {
    'customer': 'customer__name',
    'sku': 'item__sku',
    'price': 'unit_price',
    'effective': 'effective_date',
}
CM_SORT = {'vendor_material': 'vendor_material', 'wwi_product_code': 'wwi_product_code', 'vendor': 'vendor', 'price': 'price_per_kg'}
PROFORMA_SORT = {'period': 'forecast_period', 'customer': 'customer__name', 'sku': 'item__sku', 'qty': 'forecast_quantity'}


def _list_params(request, *, default_sort: str = '', default_dir: str = 'asc') -> dict:
    return list_params(
        request,
        default_sort=default_sort,
        default_dir=default_dir,
        include_status=True,
    )


def search_page_kwargs(request, *, default_sort: str = '', default_dir: str = 'asc') -> dict[str, Any]:
    p = list_params(request, default_sort=default_sort, default_dir=default_dir)
    return {
        'search': p['search'],
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


def build_journal_entries_context(
    *,
    search: str = '',
    status: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'entry_date',
    sort_dir: str = 'desc',
    **_ignored,
) -> dict[str, Any]:
    qs = JournalEntry.objects.all()
    if status:
        qs = qs.filter(status=status)
    if search:
        qs = qs.filter(
            Q(entry_number__icontains=search)
            | Q(description__icontains=search)
            | Q(reference_number__icontains=search)
        )
    qs = apply_model_sort(qs, sort_key, sort_dir, JE_SORT, default_order=('-entry_date', '-created_at'))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'search_query': search,
        'status_filter': status,
        'status_choices': JournalEntry.STATUS_CHOICES,
        'sort_key': sort_key,
        'sort_dir': sort_dir,
    })
    return ctx


def build_general_ledger_context(
    *,
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'entry_date',
    sort_dir: str = 'desc',
    **_ignored,
) -> dict[str, Any]:
    qs = GeneralLedgerEntry.objects.select_related('account', 'journal_entry', 'fiscal_period')
    if search:
        qs = qs.filter(
            Q(account__account_number__icontains=search)
            | Q(account__name__icontains=search)
            | Q(description__icontains=search)
            | Q(reference_number__icontains=search)
        )
    qs = apply_model_sort(qs, sort_key, sort_dir, GL_SORT, default_order=('-entry_date', '-id'))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx['search_query'] = search
    ctx['sort_key'] = sort_key
    ctx['sort_dir'] = sort_dir
    return ctx


def build_fiscal_periods_context(
    *,
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'start',
    sort_dir: str = 'desc',
    **_ignored,
) -> dict[str, Any]:
    qs = FiscalPeriod.objects.all()
    if search:
        qs = qs.filter(Q(period_name__icontains=search) | Q(notes__icontains=search))
    qs = apply_model_sort(qs, sort_key, sort_dir, FP_SORT, default_order=('-start_date',))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx['search_query'] = search
    ctx['sort_key'] = sort_key
    ctx['sort_dir'] = sort_dir
    return ctx


def build_bank_reconciliation_context(
    *,
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'statement_date',
    sort_dir: str = 'desc',
    **_ignored,
) -> dict[str, Any]:
    qs = BankReconciliation.objects.select_related('account')
    if search:
        qs = qs.filter(
            Q(account__account_number__icontains=search)
            | Q(account__name__icontains=search)
            | Q(notes__icontains=search)
        )
    qs = apply_model_sort(qs, sort_key, sort_dir, BR_SORT, default_order=('-statement_date',))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx['search_query'] = search
    ctx['sort_key'] = sort_key
    ctx['sort_dir'] = sort_dir
    return ctx


def build_pricing_context(
    *,
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'customer',
    sort_dir: str = 'asc',
    **_ignored,
) -> dict[str, Any]:
    qs = CustomerPricing.objects.select_related('customer', 'item')
    if search:
        qs = qs.filter(
            Q(customer__name__icontains=search)
            | Q(item__sku__icontains=search)
            | Q(item__name__icontains=search)
        )
    qs = apply_model_sort(
        qs, sort_key, sort_dir, PRICING_SORT, default_order=('customer__name', 'item__sku')
    )
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx['search_query'] = search
    ctx['sort_key'] = sort_key
    ctx['sort_dir'] = sort_dir
    return ctx


def build_cost_master_context(
    *,
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'wwi_product_code',
    sort_dir: str = 'asc',
    **_ignored,
) -> dict[str, Any]:
    qs = CostMaster.objects.all()
    if search:
        qs = qs.filter(
            Q(vendor_material__icontains=search)
            | Q(wwi_product_code__icontains=search)
            | Q(vendor__icontains=search)
        )
    qs = apply_model_sort(
        qs, sort_key, sort_dir, CM_SORT, default_order=('wwi_product_code', 'vendor_material')
    )
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx['search_query'] = search
    ctx['sort_key'] = sort_key
    ctx['sort_dir'] = sort_dir
    return ctx


def build_finance_overview_snapshot() -> dict[str, Any]:
    """Summary cards for dashboard / KPI header."""
    mark_ar_overdue()
    mark_ap_overdue()
    today = timezone.now().date()
    from erp_core.models import AccountsPayable, AccountsReceivable, Invoice

    ar_open = float(
        AccountsReceivable.objects.exclude(status__in=('paid', 'cancelled')).aggregate(
            t=Sum('balance')
        )['t']
        or 0
    )
    ap_open = float(
        AccountsPayable.objects.exclude(status__in=('paid', 'cancelled')).aggregate(
            t=Sum('balance')
        )['t']
        or 0
    )
    draft_invoices = Invoice.objects.filter(status='draft').count()
    open_periods = FiscalPeriod.objects.filter(is_closed=False).count()
    return {
        'ar_open': ar_open,
        'ap_open': ap_open,
        'draft_invoices': draft_invoices,
        'open_periods': open_periods,
        'as_of_date': today,
    }


def build_proforma_forecast_context(
    *,
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'period',
    sort_dir: str = 'desc',
    **_ignored,
) -> dict[str, Any]:
    qs = CustomerForecast.objects.select_related('customer', 'item')
    if search:
        qs = qs.filter(
            Q(customer__name__icontains=search)
            | Q(item__sku__icontains=search)
            | Q(forecast_period__icontains=search)
        )
    qs = apply_model_sort(
        qs, sort_key, sort_dir, PROFORMA_SORT, default_order=('-forecast_period', 'customer__name')
    )
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    rows = []
    total_projected = 0.0
    for fc in ctx['page'].object_list:
        price = (
            CustomerPricing.objects.filter(
                customer_id=fc.customer_id,
                item_id=fc.item_id,
                is_active=True,
            )
            .order_by('-effective_date')
            .values_list('unit_price', flat=True)
            .first()
        )
        unit_price = float(price or 0)
        extended = float(fc.forecast_quantity) * unit_price
        total_projected += extended
        rows.append({
            'forecast': fc,
            'unit_price': unit_price,
            'extended': extended,
        })
    ctx['forecast_rows'] = rows
    ctx['search_query'] = search
    ctx['sort_key'] = sort_key
    ctx['sort_dir'] = sort_dir
    ctx['page_total_projected'] = total_projected
    return ctx
