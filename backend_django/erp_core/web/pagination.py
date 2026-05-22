"""Shared pagination helpers for Django web list views."""

from __future__ import annotations

from typing import Any

from django.core.paginator import Paginator
from django.db.models import QuerySet

DEFAULT_PAGE_SIZE = 30


def paginate_queryset(
    queryset: QuerySet,
    page_number: str | int,
    *,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> dict[str, Any]:
    paginator = Paginator(queryset, page_size)
    try:
        page_num = max(1, int(page_number))
    except (TypeError, ValueError):
        page_num = 1
    page = paginator.get_page(page_num)
    return {'page': page, 'paginator': paginator}
