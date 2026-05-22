"""Shared GET params for paginated, sortable list partials."""

from __future__ import annotations

from typing import Any

from erp_core.web.table_sort import parse_sort_params


def list_params(
    request,
    *,
    default_sort: str = '',
    default_dir: str = 'asc',
    include_status: bool = False,
    include_active: bool = False,
    include_bucket: bool = False,
    include_approval: bool = False,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    sort_key, sort_dir = parse_sort_params(
        request,
        default_key=default_sort,
        default_dir=default_dir,
    )
    params: dict[str, Any] = {
        'search': (request.GET.get('q') or '').strip(),
        'page_number': request.GET.get('page', 1),
        'sort_key': sort_key,
        'sort_dir': sort_dir,
    }
    if include_status:
        params['status'] = (request.GET.get('status') or '').strip()
    if include_active:
        active = request.GET.get('active', '')
        params['active_only'] = '1' if active in ('1', 'true', 'yes') else ''
    if include_bucket:
        params['bucket'] = (request.GET.get('bucket') or '').strip()
    if include_approval:
        params['approval'] = (request.GET.get('approval') or '').strip()
    if extra:
        params.update(extra)
    return params
