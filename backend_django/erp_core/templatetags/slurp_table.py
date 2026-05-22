from django import template
from django.urls import NoReverseMatch, reverse

from erp_core.web.table_sort import next_sort_dir

register = template.Library()


@register.inclusion_tag('erp_core/partials/sortable_th.html', takes_context=True)
def sortable_th(context, field, label):
    sort_key = context.get('sort_key', '')
    sort_dir = context.get('sort_dir', 'asc')
    table_url = context.get('table_url_name', '')
    container_id = context.get('table_container_id', '')
    filters_form_id = context.get('table_filters_form_id', '')
    next_dir = next_sort_dir(sort_key, field, sort_dir)
    active = sort_key == field
    hx_url = ''
    if table_url:
        try:
            hx_url = reverse(f'web:{table_url}')
        except NoReverseMatch:
            hx_url = ''
    return {
        'label': label,
        'field': field,
        'table_hx_url': hx_url,
        'table_container_id': container_id,
        'table_filters_form_id': filters_form_id,
        'next_dir': next_dir,
        'active': active,
        'sort_dir': sort_dir if active else '',
    }


@register.inclusion_tag('erp_core/partials/table_toolbar.html', takes_context=True)
def table_toolbar(context, page_key):
    from erp_core.web.table_registry import meta_for_page

    meta = meta_for_page(page_key)
    new_url = ''
    if meta and meta.new_url_name:
        try:
            new_url = reverse(f'web:{meta.new_url_name}')
        except NoReverseMatch:
            new_url = ''
    return {
        'new_url': new_url,
        'new_label': meta.new_label if meta else 'New',
        'show_new': bool(new_url),
    }


@register.inclusion_tag('erp_core/partials/row_delete_form.html')
def row_delete(delete_url_name, pk, *, confirm_msg='Delete this record?'):
    try:
        action = reverse(f'web:{delete_url_name}', kwargs={'pk': pk})
    except NoReverseMatch:
        action = ''
    return {
        'action': action,
        'confirm_msg': confirm_msg,
        'show': bool(action),
    }
