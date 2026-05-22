"""Sales module views."""

from django.views.generic import DetailView, TemplateView

from erp_core.models import Customer, SalesOrder
from erp_core.web.sales import (
    base_sales_order_queryset,
    build_customers_page_context,
    build_sales_orders_page_context,
    sales_order_customer_display,
)
from erp_core.web.list_params import list_params
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


def _customer_list_params(request) -> dict:
    active = request.GET.get('active', '')
    p = list_params(request, default_sort='name', include_active=False)
    return {
        'active_only': '1' if active in ('1', 'true', 'yes') else '',
        'search': p['search'],
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


def _order_list_params(request) -> dict:
    p = list_params(request, default_sort='order_date', default_dir='desc', include_status=True)
    return {
        'status': p.get('status', ''),
        'search': p['search'],
        'page_number': p['page_number'],
        'sort_key': p['sort_key'],
        'sort_dir': p['sort_dir'],
    }


class SalesIndexView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/sales_index.html'
    nav_section = 'sales'


class SalesCustomersView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/sales_customers.html'
    nav_section = 'sales'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_customers_page_context(**_customer_list_params(self.request)))
        return context


class CustomersTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/customers_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _customer_list_params(self.request)
        context.update(build_customers_page_context(**params))
        enrich_table_partial_context(
            context, page_key='sales-customers', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context


class CustomerDetailView(SlurpLoginRequiredMixin, SlurpWebContextMixin, DetailView):
    model = Customer
    template_name = 'erp_core/customer_detail.html'
    context_object_name = 'customer'
    nav_section = 'sales'


class SalesOrdersView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/sales_orders.html'
    nav_section = 'sales'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(build_sales_orders_page_context(**_order_list_params(self.request)))
        return context


class SalesOrdersTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/sales_orders_table.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = _order_list_params(self.request)
        context.update(build_sales_orders_page_context(**params))
        enrich_table_partial_context(
            context, page_key='sales-orders', sort_key=params['sort_key'], sort_dir=params['sort_dir']
        )
        return context


class SalesOrderDetailView(SlurpLoginRequiredMixin, SlurpWebContextMixin, DetailView):
    model = SalesOrder
    template_name = 'erp_core/sales_order_detail.html'
    context_object_name = 'order'
    nav_section = 'sales'

    def get_queryset(self):
        return base_sales_order_queryset().prefetch_related('items__item')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = context['order']
        user = self.request.user
        context['customer_display'] = sales_order_customer_display(order)
        context['is_staff'] = user.is_staff
        context['packing_list_url'] = f'/api/sales-orders/{order.pk}/packing-list/'
        context['pick_list_url'] = f'/api/sales-orders/{order.pk}/pick-list/'
        total_allocated = sum(float(i.quantity_allocated or 0) for i in order.items.all())
        context['total_allocated'] = total_allocated
        context['can_issue'] = order.status == 'draft'
        context['can_allocate'] = (
            not order.drop_ship
            and order.status in ('issued', 'allocated', 'ready_for_shipment')
        )
        context['can_ship'] = order.status in ('issued', 'ready_for_shipment')
        context['can_cancel'] = order.status not in ('shipped', 'completed', 'cancelled')
        context['can_revert'] = (
            user.is_staff
            and order.status in ('issued', 'allocated', 'ready_for_shipment')
        )
        context['needs_drop_ship_confirm'] = (
            order.drop_ship
            and order.status in ('issued', 'allocated')
            and total_allocated < sum(float(i.quantity_ordered or 0) for i in order.items.all()) - 1e-6
        )
        return context
