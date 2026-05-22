"""Call DRF ViewSet handlers from Django web views (session auth)."""

from __future__ import annotations

from typing import Any, Optional

from django.contrib.auth.models import AnonymousUser
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate


def _authenticate(request, user):
    if user and not isinstance(user, AnonymousUser):
        force_authenticate(request, user=user)


def call_viewset_create(
    viewset_class,
    user,
    data: dict[str, Any],
    *,
    url: str = '/api/internal/',
) -> Response:
    factory = APIRequestFactory()
    django_request = factory.post(url, data, format='json')
    _authenticate(django_request, user)
    return viewset_class.as_view({'post': 'create'})(django_request)


def call_viewset_destroy(
    viewset_class,
    user,
    pk: int,
    *,
    url: str = '/api/internal/',
) -> Response:
    factory = APIRequestFactory()
    django_request = factory.delete(url)
    _authenticate(django_request, user)
    return viewset_class.as_view({'delete': 'destroy'})(django_request, pk=pk)


def call_viewset_update(
    viewset_class,
    user,
    pk: int,
    data: dict[str, Any],
    *,
    partial: bool = False,
    url: str = '/api/internal/',
) -> Response:
    factory = APIRequestFactory()
    method = 'patch' if partial else 'put'
    django_request = getattr(factory, method)(url, data, format='json')
    _authenticate(django_request, user)
    action = 'partial_update' if partial else 'update'
    return viewset_class.as_view({method: action})(django_request, pk=pk)


def call_viewset_action(
    viewset_class,
    action_name: str,
    user,
    *,
    pk: Optional[int] = None,
    data: Optional[dict[str, Any]] = None,
    url: Optional[str] = None,
    extra_headers: Optional[dict[str, str]] = None,
) -> Response:
    factory = APIRequestFactory()
    path = url or '/api/internal/'
    payload = data if data is not None else {}
    django_request = factory.post(path, payload, format='json')
    if extra_headers:
        for key, value in extra_headers.items():
            meta_key = key.upper().replace('-', '_')
            if not meta_key.startswith('HTTP_'):
                meta_key = f'HTTP_{meta_key}'
            django_request.META[meta_key] = value
    _authenticate(django_request, user)
    view = viewset_class.as_view({'post': action_name})
    if pk is not None:
        return view(django_request, pk=pk)
    return view(django_request)


def call_viewset_list_action(
    viewset_class,
    action_name: str,
    user,
    *,
    query_params: Optional[dict[str, str]] = None,
    url: str = '/api/internal/',
) -> Response:
    factory = APIRequestFactory()
    django_request = factory.get(url, query_params or {})
    _authenticate(django_request, user)
    return viewset_class.as_view({'get': action_name})(django_request)


def call_viewset_detail_get_action(
    viewset_class,
    action_name: str,
    user,
    pk: int,
    *,
    query_params: Optional[dict[str, str]] = None,
    url: str = '/api/internal/',
) -> Response:
    """GET on a detail @action (e.g. coa_release_preview)."""
    factory = APIRequestFactory()
    django_request = factory.get(url, query_params or {})
    _authenticate(django_request, user)
    return viewset_class.as_view({'get': action_name})(django_request, pk=pk)


def response_error_message(response: Response) -> str:
    data = response.data
    if isinstance(data, dict):
        if data.get('error'):
            return str(data['error'])
        if data.get('detail'):
            return str(data['detail'])
        parts = []
        for key, val in data.items():
            if isinstance(val, (list, dict)):
                parts.append(f'{key}: {val}')
            else:
                parts.append(f'{key}: {val}')
        if parts:
            return '; '.join(parts)
    if isinstance(data, list) and data:
        return str(data[0])
    return str(data)


def response_success_message(response: Response, default: str = 'Done.') -> str:
    data = response.data
    if isinstance(data, dict) and data.get('message'):
        return str(data['message'])
    return default


def handle_api_response(request, response: Response, *, success_msg: str, redirect_to: str):
    """Flash message and return redirect URL string."""
    from django.contrib import messages
    from django.shortcuts import redirect

    if response.status_code >= 400:
        messages.error(request, response_error_message(response))
    else:
        messages.success(request, success_msg)
    return redirect(redirect_to)
