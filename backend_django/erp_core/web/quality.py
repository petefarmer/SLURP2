"""Quality vendor list helpers."""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet

from erp_core.models import Vendor
from erp_core.web.pagination import DEFAULT_PAGE_SIZE, paginate_queryset
from erp_core.web.table_sort import apply_model_sort

VENDOR_SORT_FIELDS = {
    'name': 'name',
    'vendor_id': 'vendor_id',
    'approval': 'approval_status',
    'contact': 'contact_name',
    'email': 'email',
}


def base_vendor_queryset() -> QuerySet[Vendor]:
    return Vendor.objects.all()


def filter_vendors_queryset(
    queryset: QuerySet[Vendor],
    *,
    approval_status: str = '',
    search: str = '',
) -> QuerySet[Vendor]:
    if approval_status:
        queryset = queryset.filter(approval_status=approval_status)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(name__icontains=q)
            | Q(vendor_id__icontains=q)
            | Q(contact_name__icontains=q)
            | Q(email__icontains=q)
        )
    return queryset


def build_vendors_page_context(
    *,
    approval_status: str = '',
    search: str = '',
    page_number: str | int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
    sort_key: str = 'name',
    sort_dir: str = 'asc',
) -> dict[str, Any]:
    qs = filter_vendors_queryset(base_vendor_queryset(), approval_status=approval_status, search=search)
    qs = apply_model_sort(qs, sort_key, sort_dir, VENDOR_SORT_FIELDS, default_order=('name',))
    ctx = paginate_queryset(qs, page_number, page_size=page_size)
    ctx.update({
        'approval_filter': approval_status,
        'search_query': (search or '').strip(),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'approval_choices': Vendor.APPROVAL_STATUS_CHOICES,
        'pending_count': base_vendor_queryset().filter(approval_status='pending').count(),
    })
    return ctx
