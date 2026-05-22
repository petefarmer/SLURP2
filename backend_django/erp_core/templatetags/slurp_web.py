from django import template

from erp_core.web.sales import sales_order_customer_display
from erp_core.web.invoices import (
    aging_css_class,
    aging_label,
    get_customer_display_name,
    get_payment_terms_display,
    get_tracking_display,
    status_display,
)

register = template.Library()


@register.filter
def invoice_status_label(status):
    return status_display(status)


@register.filter
def invoice_customer_name(invoice):
    return get_customer_display_name(invoice)


@register.filter
def invoice_payment_terms(invoice):
    return get_payment_terms_display(invoice)


@register.filter
def invoice_tracking(invoice):
    return get_tracking_display(invoice)


@register.filter
def invoice_aging_label(days):
    return aging_label(int(days))


@register.filter
def invoice_aging_class(days):
    return aging_css_class(int(days))


@register.filter
def so_customer_name(order):
    return sales_order_customer_display(order)
