"""Helpers to attach sort/delete context to table partials."""

from __future__ import annotations

from typing import Any

from erp_core.web.table_registry import TABLE_LIST_META, TableListMeta
from erp_core.web.table_sort import sort_context


def meta_for_table_url(table_url_name: str) -> TableListMeta | None:
    for meta in TABLE_LIST_META.values():
        if meta.table_url_name == table_url_name:
            return meta
    return None


def enrich_table_partial_context(
    ctx: dict[str, Any],
    *,
    page_key: str | None = None,
    table_url_name: str | None = None,
    sort_key: str = '',
    sort_dir: str = 'asc',
) -> dict[str, Any]:
    meta = None
    if page_key:
        meta = TABLE_LIST_META.get(page_key)
    if meta is None and table_url_name:
        meta = meta_for_table_url(table_url_name)
    if meta is None:
        return ctx
    ctx.update(
        sort_context(
            sort_key=sort_key or meta.default_sort,
            sort_dir=sort_dir or meta.default_sort_dir,
            table_url_name=meta.table_url_name,
            container_id=meta.container_id,
            filters_form_id=meta.filters_form_id,
        )
    )
    if meta.allow_delete and meta.delete_url_name:
        ctx['allow_delete'] = True
        ctx['delete_url_name'] = meta.delete_url_name
    return ctx
