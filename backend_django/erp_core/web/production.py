"""Production batch list helpers."""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet

from erp_core.models import ProductionBatch
from erp_core.web.pagination import DEFAULT_PAGE_SIZE, paginate_queryset
from erp_core.web.table_sort import apply_model_sort

BATCH_SORT_FIELDS = {
    'batch_number': 'batch_number',
    'sku': 'finished_good_item__sku',
    'production_date': 'production_date',
    'status': 'status',
    'quantity': 'quantity_produced',
}

OPEN_STATUSES = ('draft', 'scheduled', 'in_progress')


def base_batch_queryset() -> QuerySet[ProductionBatch]:
    return ProductionBatch.objects.select_related('finished_good_item').all()


def filter_batches_queryset(
    queryset: QuerySet[ProductionBatch],
    *,
    bucket: str = '',
    search: str = '',
) -> QuerySet[ProductionBatch]:
    if bucket == 'open':
        queryset = queryset.filter(status__in=OPEN_STATUSES)
    elif bucket == 'closed':
        queryset = queryset.filter(status='closed')
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(batch_number__icontains=q)
            | Q(finished_good_item__sku__icontains=q)
            | Q(finished_good_item__name__icontains=q)
            | Q(notes__icontains=q)
        )
    return queryset


def build_batches_page_context(
    *,
    bucket: str = '',
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'production_date',
    sort_dir: str = 'desc',
) -> dict[str, Any]:
    qs = filter_batches_queryset(base_batch_queryset(), bucket=bucket, search=search)
    qs = apply_model_sort(
        qs, sort_key, sort_dir, BATCH_SORT_FIELDS, default_order=('-production_date', '-created_at')
    )
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'bucket_filter': bucket,
        'search_query': (search or '').strip(),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'status_choices': ProductionBatch.STATUS_CHOICES,
        'open_count': base_batch_queryset().filter(status__in=OPEN_STATUSES).count(),
    })
    return ctx
