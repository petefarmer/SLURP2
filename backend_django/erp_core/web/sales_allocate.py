"""Build allocate payloads for the Django web UI (FIFO auto-allocate)."""

from __future__ import annotations

from erp_core.lot_display_quantities import compute_lot_quantity_breakdown
from erp_core.models import Lot, SalesOrder


def build_fifo_allocate_payload(sales_order: SalesOrder) -> dict:
    """
    Allocate from oldest received lots first (accepted/on_hold, available qty > 0).
    Returns body for POST /api/sales-orders/{id}/allocate/.
    """
    items_data = []
    for so_item in sales_order.items.select_related('item').all():
        ordered = float(so_item.quantity_ordered or 0)
        already = float(so_item.quantity_allocated or 0)
        need = ordered - already
        if need <= 1e-6:
            items_data.append({
                'item_id': so_item.item_id,
                'is_distributed': False,
                'allocations': [],
            })
            continue

        lots = (
            Lot.objects.filter(
                item_id=so_item.item_id,
                status__in=['accepted', 'on_hold'],
            )
            .order_by('received_date', 'id')
        )
        allocations = []
        for lot in lots:
            if need <= 1e-6:
                break
            avail = float(compute_lot_quantity_breakdown(lot)['quantity_available_for_use'])
            if avail <= 1e-6:
                continue
            take = min(need, avail)
            allocations.append({'lot_id': lot.id, 'quantity': take})
            need -= take

        items_data.append({
            'item_id': so_item.item_id,
            'is_distributed': False,
            'allocations': allocations,
        })

    return {'items': items_data, 'allow_prerepack_allocation': False}
