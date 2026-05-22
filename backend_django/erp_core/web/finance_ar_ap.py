"""Accounts receivable / payable list helpers."""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet, Sum
from django.utils import timezone

from erp_core.models import AccountsPayable, AccountsReceivable
from erp_core.web.pagination import DEFAULT_PAGE_SIZE, paginate_queryset
from erp_core.web.table_sort import apply_model_sort

AR_SORT = {
    'due_date': 'due_date',
    'customer': 'customer_name',
    'balance': 'balance',
    'status': 'status',
    'invoice': 'invoice__invoice_number',
}
AP_SORT = {
    'due_date': 'due_date',
    'vendor': 'vendor_name',
    'balance': 'balance',
    'status': 'status',
    'po': 'purchase_order__po_number',
}


def mark_ar_overdue(today=None) -> int:
    today = today or timezone.now().date()
    return AccountsReceivable.objects.filter(
        status='open',
        due_date__lt=today,
    ).update(status='overdue')


def mark_ap_overdue(today=None) -> int:
    today = today or timezone.now().date()
    return AccountsPayable.objects.filter(
        status='open',
        due_date__lt=today,
    ).update(status='overdue')


def base_ar_queryset() -> QuerySet[AccountsReceivable]:
    return AccountsReceivable.objects.select_related('invoice', 'sales_order').all()


def filter_ar_queryset(
    queryset: QuerySet[AccountsReceivable],
    *,
    status: str = '',
    search: str = '',
) -> QuerySet[AccountsReceivable]:
    if status:
        queryset = queryset.filter(status=status)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(customer_name__icontains=q)
            | Q(customer_id__icontains=q)
            | Q(invoice__invoice_number__icontains=q)
            | Q(sales_order__so_number__icontains=q)
        )
    return queryset


def build_ar_page_context(
    *,
    status: str = '',
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'due_date',
    sort_dir: str = 'asc',
) -> dict[str, Any]:
    mark_ar_overdue()
    qs = filter_ar_queryset(base_ar_queryset(), status=status, search=search)
    qs = apply_model_sort(qs, sort_key, sort_dir, AR_SORT, default_order=('due_date', 'customer_name'))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'status_filter': status,
        'search_query': (search or '').strip(),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'status_choices': AccountsReceivable.STATUS_CHOICES,
        'open_balance': float(
            base_ar_queryset()
            .exclude(status__in=('paid', 'cancelled'))
            .aggregate(total=Sum('balance'))['total']
            or 0
        ),
    })
    return ctx


def base_ap_queryset() -> QuerySet[AccountsPayable]:
    return AccountsPayable.objects.select_related('purchase_order').all()


def filter_ap_queryset(
    queryset: QuerySet[AccountsPayable],
    *,
    status: str = '',
    search: str = '',
) -> QuerySet[AccountsPayable]:
    if status:
        queryset = queryset.filter(status=status)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(vendor_name__icontains=q)
            | Q(vendor_id__icontains=q)
            | Q(invoice_number__icontains=q)
            | Q(purchase_order__po_number__icontains=q)
        )
    return queryset


def build_ap_page_context(
    *,
    status: str = '',
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'due_date',
    sort_dir: str = 'asc',
) -> dict[str, Any]:
    mark_ap_overdue()
    qs = filter_ap_queryset(base_ap_queryset(), status=status, search=search)
    qs = apply_model_sort(qs, sort_key, sort_dir, AP_SORT, default_order=('due_date', 'vendor_name'))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'status_filter': status,
        'search_query': (search or '').strip(),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'status_choices': AccountsPayable.STATUS_CHOICES,
        'open_balance': float(
            base_ap_queryset()
            .exclude(status__in=('paid', 'cancelled'))
            .aggregate(total=Sum('balance'))['total']
            or 0
        ),
    })
    return ctx
