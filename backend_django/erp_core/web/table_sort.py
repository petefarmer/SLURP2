"""Sort query params and queryset ordering for HTMX table partials."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet


def parse_sort_params(
    request,
    *,
    default_key: str = '',
    default_dir: str = 'asc',
) -> tuple[str, str]:
    sort_key = (request.GET.get('sort') or default_key or '').strip()
    sort_dir = (request.GET.get('dir') or default_dir or 'asc').strip().lower()
    if sort_dir not in ('asc', 'desc'):
        sort_dir = default_dir if default_dir in ('asc', 'desc') else 'asc'
    return sort_key, sort_dir


def next_sort_dir(sort_key: str, field: str, current_dir: str) -> str:
    if sort_key == field and current_dir == 'asc':
        return 'desc'
    return 'asc'


def apply_model_sort(
    queryset: QuerySet,
    sort_key: str,
    sort_dir: str,
    field_map: dict[str, str],
    *,
    default_order: tuple[str, ...] | list[str],
) -> QuerySet:
    if not sort_key or sort_key not in field_map:
        return queryset.order_by(*default_order)
    prefix = '-' if sort_dir == 'desc' else ''
    field = field_map[sort_key]
    tie_breaker = default_order[0] if default_order else 'pk'
    if tie_breaker.lstrip('-') == field.lstrip('-'):
        return queryset.order_by(f'{prefix}{field}')
    return queryset.order_by(f'{prefix}{field}', tie_breaker)


def sort_context(
    *,
    sort_key: str,
    sort_dir: str,
    table_url_name: str,
    container_id: str,
    filters_form_id: str = '',
) -> dict[str, Any]:
    return {
        'sort_key': sort_key,
        'sort_dir': sort_dir,
        'table_url_name': table_url_name,
        'table_container_id': container_id,
        'table_filters_form_id': filters_form_id,
    }
