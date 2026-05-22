"""Sales CRM and order list helpers."""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet

from erp_core.models import Customer, SalesOrder
from erp_core.web.pagination import DEFAULT_PAGE_SIZE, paginate_queryset
from erp_core.web.table_sort import apply_model_sort

CUSTOMER_SORT_FIELDS = {
    'name': 'name',
    'customer_id': 'customer_id',
    'contact': 'contact_name',
    'email': 'email',
    'active': 'is_active',
}
ORDER_SORT_FIELDS = {
    'so_number': 'so_number',
    'customer': 'customer_name',
    'status': 'status',
    'order_date': 'order_date',
    'ship_date': 'requested_ship_date',
    'total': 'grand_total',
}


def base_customer_queryset() -> QuerySet[Customer]:
    return Customer.objects.all()


def filter_customers_queryset(
    queryset: QuerySet[Customer],
    *,
    active_only: str = '',
    search: str = '',
) -> QuerySet[Customer]:
    if active_only in ('1', 'true', 'yes'):
        queryset = queryset.filter(is_active=True)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(name__icontains=q)
            | Q(customer_id__icontains=q)
            | Q(contact_name__icontains=q)
            | Q(email__icontains=q)
        )
    return queryset


def build_customers_page_context(
    *,
    active_only: str = '',
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'name',
    sort_dir: str = 'asc',
) -> dict[str, Any]:
    qs = filter_customers_queryset(base_customer_queryset(), active_only=active_only, search=search)
    qs = apply_model_sort(qs, sort_key, sort_dir, CUSTOMER_SORT_FIELDS, default_order=('name',))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'active_only': active_only in ('1', 'true', 'yes'),
        'search_query': (search or '').strip(),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
    })
    return ctx


def base_sales_order_queryset() -> QuerySet[SalesOrder]:
    return SalesOrder.objects.select_related('customer', 'ship_to_location').all()


def filter_sales_orders_queryset(
    queryset: QuerySet[SalesOrder],
    *,
    status: str = '',
    search: str = '',
) -> QuerySet[SalesOrder]:
    if status:
        queryset = queryset.filter(status=status)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(so_number__icontains=q)
            | Q(customer_name__icontains=q)
            | Q(customer__name__icontains=q)
            | Q(customer_reference_number__icontains=q)
            | Q(tracking_number__icontains=q)
        )
    return queryset


def sales_order_customer_display(order: SalesOrder) -> str:
    if (order.customer_name or '').strip():
        return order.customer_name.strip()
    if order.customer_id and order.customer is not None:
        return order.customer.name
    return '—'


def build_sales_orders_page_context(
    *,
    status: str = '',
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'order_date',
    sort_dir: str = 'desc',
) -> dict[str, Any]:
    qs = filter_sales_orders_queryset(base_sales_order_queryset(), status=status, search=search)
    qs = apply_model_sort(
        qs, sort_key, sort_dir, ORDER_SORT_FIELDS, default_order=('-order_date', '-created_at')
    )
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'status_filter': status,
        'search_query': (search or '').strip(),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'status_choices': SalesOrder.STATUS_CHOICES,
        'draft_count': base_sales_order_queryset().filter(status='draft').count(),
    })
    return ctx
