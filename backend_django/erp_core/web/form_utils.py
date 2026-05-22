"""Helpers to build API payloads from Django form POST data."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from django.utils import timezone


def post_bool(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return str(value).lower() in ('true', '1', 'yes', 'on')


def post_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def post_int(value, default: int | None = None) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def datetime_from_date_field(date_str: str) -> str:
    """ISO datetime string for DRF (date-only input)."""
    if not (date_str or '').strip():
        return timezone.now().isoformat()
    d = (date_str or '').strip()
    if 'T' in d:
        return d
    return f'{d}T12:00:00'


def parse_sales_order_lines(post) -> list[dict[str, Any]]:
    """Parse line_item_N_* fields from POST into items array."""
    lines = []
    index = 0
    while True:
        item_id = post.get(f'line_item_{index}_item_id')
        if item_id is None and index > 0:
            break
        if not item_id:
            index += 1
            if index > 50:
                break
            continue
        qty = post_float(post.get(f'line_item_{index}_quantity'), 0)
        if qty <= 0:
            index += 1
            continue
        lines.append({
            'item_id': post_int(item_id),
            'quantity_ordered': qty,
            'unit_price': post_float(post.get(f'line_item_{index}_unit_price'), 0) or None,
            'notes': (post.get(f'line_item_{index}_notes') or '').strip(),
        })
        index += 1
        if index > 50:
            break
    return lines


def parse_po_lines(post) -> list[dict[str, Any]]:
    lines = []
    for index in range(20):
        item_id = post.get(f'po_line_{index}_item_id')
        if not item_id:
            continue
        qty = post_float(post.get(f'po_line_{index}_quantity'), 0)
        if qty <= 0:
            continue
        lines.append({
            'item': post_int(item_id),
            'item_id': post_int(item_id),
            'quantity_ordered': qty,
            'unit_cost': post_float(post.get(f'po_line_{index}_unit_cost'), 0) or None,
            'notes': (post.get(f'po_line_{index}_notes') or '').strip(),
        })
    return lines
