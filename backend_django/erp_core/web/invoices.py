"""Invoice list/detail helpers for the Django web UI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Optional

from django.db.models import Q, QuerySet
from django.utils import timezone

from erp_core.invoice_helpers import resolve_customer_for_invoice, resolve_payment_terms_for_invoice
from erp_core.models import Invoice

INVOICES_PAGE_SIZE = 30

STATUS_LABELS = {
    'draft': 'Draft',
    'sent': 'Issued',
    'paid': 'Paid',
    'overdue': 'Overdue',
    'cancelled': 'Cancelled',
}

SORT_FIELDS = {
    'invoice_number': 'invoice_number',
    'customer': 'customer_vendor_name',
    'invoice_date': 'invoice_date',
    'due_date': 'due_date',
    'grand_total': 'grand_total',
    'status': 'status',
}


def status_display(status: str) -> str:
    return STATUS_LABELS.get(status, status.replace('_', ' ').title())


def aging_label(days: int) -> str:
    if days < 0:
        return 'Current'
    if days <= 90:
        return f'{days} days'
    return f'{days}+ days'


def aging_css_class(days: int) -> str:
    if days < 0:
        return 'aging-current'
    if days <= 30:
        return 'aging-0-30'
    if days <= 60:
        return 'aging-31-60'
    if days <= 90:
        return 'aging-61-90'
    return 'aging-90-plus'


def mark_sent_invoices_overdue(today: Optional[date] = None) -> int:
    """Match API list behavior: sent + past due_date → overdue."""
    today = today or timezone.now().date()
    return Invoice.objects.filter(status='sent', due_date__lt=today).update(status='overdue')


def get_customer_display_name(invoice: Invoice) -> str:
    name = (invoice.customer_vendor_name or '').strip()
    if name:
        return name
    so = getattr(invoice, 'sales_order', None)
    if so is not None:
        if (getattr(so, 'customer_name', None) or '').strip():
            return so.customer_name.strip()
        customer = getattr(so, 'customer', None)
        if customer is not None and getattr(customer, 'name', None):
            return customer.name
    customer = resolve_customer_for_invoice(invoice)
    if customer is not None:
        return customer.name
    return '—'


def get_payment_terms_display(invoice: Invoice) -> str:
    terms = (resolve_payment_terms_for_invoice(invoice) or '').strip()
    return terms or '—'


def get_tracking_display(invoice: Invoice) -> str:
    so = getattr(invoice, 'sales_order', None)
    if so is not None and (getattr(so, 'tracking_number', None) or '').strip():
        return so.tracking_number.strip()
    return '—'


def validate_status_change(invoice: Invoice, new_status: str) -> Optional[str]:
    """Return error message if status cannot be set, else None."""
    if new_status not in dict(Invoice.STATUS_CHOICES):
        return 'Invalid status.'
    if new_status == 'sent' and invoice.sales_order_id:
        so = invoice.sales_order
        if so is not None:
            carrier = (getattr(so, 'carrier', None) or '').strip()
            tracking = (getattr(so, 'tracking_number', None) or '').strip()
            if not carrier or not tracking:
                return (
                    'Carrier and tracking number must be on the sales order '
                    'before marking Issued.'
                )
    return None


def base_invoice_queryset() -> QuerySet[Invoice]:
    return (
        Invoice.objects.select_related(
            'sales_order',
            'sales_order__customer',
            'contact',
            'contact__customer',
        )
        .prefetch_related('items')
        .all()
    )


def filter_invoices_queryset(
    queryset: QuerySet[Invoice],
    *,
    status: str = '',
    search: str = '',
) -> QuerySet[Invoice]:
    if status:
        queryset = queryset.filter(status=status)
    q = (search or '').strip()
    if q:
        queryset = queryset.filter(
            Q(invoice_number__icontains=q)
            | Q(customer_vendor_name__icontains=q)
            | Q(sales_order__so_number__icontains=q)
            | Q(sales_order__customer_name__icontains=q)
            | Q(sales_order__customer__name__icontains=q)
        )
    return queryset


def order_invoices_queryset(
    queryset: QuerySet[Invoice],
    sort_key: str,
    sort_dir: str,
) -> QuerySet[Invoice]:
    field = SORT_FIELDS.get(sort_key, 'invoice_date')
    prefix = '' if sort_dir == 'asc' else '-'
    if sort_key == 'customer':
        return queryset.order_by(f'{prefix}customer_vendor_name', f'{prefix}invoice_number')
    return queryset.order_by(f'{prefix}{field}', f'-invoice_number')


def build_invoices_page_context(
    *,
    status: str = '',
    search: str = '',
    sort_key: str = 'invoice_date',
    sort_dir: str = 'desc',
    page_number: str | int = 1,
) -> dict[str, Any]:
    from django.core.paginator import Paginator

    mark_sent_invoices_overdue()
    qs = order_invoices_queryset(
        filter_invoices_queryset(base_invoice_queryset(), status=status, search=search),
        sort_key,
        sort_dir,
    )
    paginator = Paginator(qs, INVOICES_PAGE_SIZE)
    try:
        page_num = max(1, int(page_number))
    except (TypeError, ValueError):
        page_num = 1
    page = paginator.get_page(page_num)
    draft_count = Invoice.objects.filter(status='draft').count()
    return {
        'page': page,
        'paginator': paginator,
        'status_filter': status,
        'search_query': search,
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'draft_count': draft_count,
        'status_choices': Invoice.STATUS_CHOICES,
    }


@dataclass
class AgingBucket:
    key: str
    title: str
    invoices: list
    total: float


def compute_aging_report() -> dict[str, Any]:
    mark_sent_invoices_overdue()
    open_invoices = base_invoice_queryset().exclude(status__in=('paid', 'cancelled'))
    buckets: dict[str, list] = {
        'current': [],
        '0_30': [],
        '31_60': [],
        '61_90': [],
        '90_plus': [],
    }
    for inv in open_invoices:
        days = inv.days_aging
        if days < 0:
            buckets['current'].append(inv)
        elif days <= 30:
            buckets['0_30'].append(inv)
        elif days <= 60:
            buckets['31_60'].append(inv)
        elif days <= 90:
            buckets['61_90'].append(inv)
        else:
            buckets['90_plus'].append(inv)

    def bucket_total(items):
        return sum(float(getattr(i, 'grand_total', 0) or 0) for i in items)

    result_buckets = {
        'current': AgingBucket('current', 'Current (Not Due)', buckets['current'], bucket_total(buckets['current'])),
        '0_30': AgingBucket('0_30', '0–30 Days', buckets['0_30'], bucket_total(buckets['0_30'])),
        '31_60': AgingBucket('31_60', '31–60 Days', buckets['31_60'], bucket_total(buckets['31_60'])),
        '61_90': AgingBucket('61_90', '61–90 Days', buckets['61_90'], bucket_total(buckets['61_90'])),
        '90_plus': AgingBucket('90_plus', '90+ Days', buckets['90_plus'], bucket_total(buckets['90_plus'])),
    }
    grand = sum(b.total for b in result_buckets.values())
    return {'buckets': result_buckets, 'grand_total': grand}
