"""Context builders for the top-level SLURP dashboard."""

from __future__ import annotations

from typing import Any

from django.urls import reverse
from django.utils import timezone

from erp_core.models import Customer, Item, PurchaseOrder, SalesOrder, Vendor
from erp_core.web.finance_lists import build_finance_overview_snapshot
from erp_core.web.inventory_lots import base_lot_queryset
from erp_core.web.production import OPEN_STATUSES, base_batch_queryset
from erp_core.web.quality import base_vendor_queryset


def build_home_dashboard_snapshot() -> dict[str, Any]:
    """Cross-module counts and finance snapshot for the home dashboard."""
    finance = build_finance_overview_snapshot()
    return {
        'as_of_date': timezone.now().date(),
        'inventory': {
            'items': Item.objects.count(),
            'lots_on_hand': base_lot_queryset().filter(quantity_remaining__gt=0).count(),
            'draft_pos': PurchaseOrder.objects.filter(status='draft').count(),
            'url': reverse('web:inventory-lots'),
        },
        'sales': {
            'customers': Customer.objects.filter(is_active=True).count(),
            'draft_orders': SalesOrder.objects.filter(status='draft').count(),
            'open_orders': SalesOrder.objects.exclude(
                status__in=('shipped', 'completed', 'cancelled'),
            ).count(),
            'url': reverse('web:sales-orders'),
        },
        'production': {
            'open_batches': base_batch_queryset().filter(status__in=OPEN_STATUSES).count(),
            'url': reverse('web:production-batches'),
        },
        'quality': {
            'vendors': base_vendor_queryset().count(),
            'pending_approval': base_vendor_queryset().filter(approval_status='pending').count(),
            'url': reverse('web:quality-vendors'),
        },
        'finance': {
            **finance,
            'url': reverse('web:finance-dashboard'),
        },
    }
