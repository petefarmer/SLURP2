"""Inventory lot list helpers."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.db.models import Q, QuerySet
from django.utils import timezone

from erp_core.models import Lot
from erp_core.web.pagination import DEFAULT_PAGE_SIZE, paginate_queryset
from erp_core.web.table_sort import apply_model_sort

LOT_SORT_FIELDS = {
    'lot_number': 'lot_number',
    'vendor_lot': 'vendor_lot_number',
    'sku': 'item__sku',
    'item': 'item__name',
    'vendor': 'item__vendor',
    'remaining': 'quantity_remaining',
    'received': 'quantity',
    'status': 'status',
    'po': 'po_number',
    'received_date': 'received_date',
}


def lot_visibility_query(*, show_all_depleted: bool = False) -> Q:
    """Match inventory table: on-hand or depleted within the last 24 hours."""
    if show_all_depleted:
        return Q()
    cutoff = timezone.now() - timedelta(hours=24)
    return Q(quantity_remaining__gt=0) | Q(depleted_at__gte=cutoff)


def base_lot_queryset() -> QuerySet[Lot]:
    return Lot.objects.select_related('item', 'pack_size').filter(
        status__in=['accepted', 'on_hold', 'rejected'],
    )


def filter_lots_queryset(
    queryset: QuerySet[Lot],
    *,
    search: str = '',
    status: str = '',
    on_hand_only: bool = False,
    show_all_depleted: bool = False,
) -> QuerySet[Lot]:
    queryset = queryset.filter(lot_visibility_query(show_all_depleted=show_all_depleted))
    if on_hand_only:
        queryset = queryset.filter(quantity_remaining__gt=0)
    if status:
        queryset = queryset.filter(status=status)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(lot_number__icontains=q)
            | Q(vendor_lot_number__icontains=q)
            | Q(po_number__icontains=q)
            | Q(item__sku__icontains=q)
            | Q(item__name__icontains=q)
            | Q(item__vendor__icontains=q)
        )
    return queryset


def build_lots_page_context(
    *,
    search: str = '',
    status: str = '',
    on_hand_only: bool = False,
    show_all_depleted: bool = False,
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'received_date',
    sort_dir: str = 'desc',
) -> dict[str, Any]:
    qs = filter_lots_queryset(
        base_lot_queryset(),
        search=search,
        status=status,
        on_hand_only=on_hand_only,
        show_all_depleted=show_all_depleted,
    )
    qs = apply_model_sort(
        qs, sort_key, sort_dir, LOT_SORT_FIELDS, default_order=('-received_date', '-created_at')
    )
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'search_query': (search or '').strip(),
        'status_filter': status,
        'on_hand_only': on_hand_only,
        'show_all_depleted': show_all_depleted,
        'status_choices': Lot.STATUS_CHOICES,
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'on_hand_count': base_lot_queryset()
        .filter(quantity_remaining__gt=0)
        .filter(status__in=['accepted', 'on_hold'])
        .count(),
    })
    return ctx
