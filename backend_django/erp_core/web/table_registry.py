"""Per-list metadata: New button target, default sort, delete capability."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TableListMeta:
    """Toolbar and table partial wiring for a main list page."""

    table_url_name: str
    container_id: str
    filters_form_id: str = ''
    new_url_name: Optional[str] = None
    new_label: str = 'New'
    default_sort: str = ''
    default_sort_dir: str = 'asc'
    allow_delete: bool = False
    delete_url_name: Optional[str] = None


# Keys match main page template / partial container ids where applicable.
TABLE_LIST_META: dict[str, TableListMeta] = {
    'inventory-items': TableListMeta(
        'inventory-items-table', 'items-table-container', 'items-search',
        new_url_name='item-create', new_label='Item',
        default_sort='sku', allow_delete=True, delete_url_name='item-delete',
    ),
    'inventory-lots': TableListMeta(
        'inventory-lots-table', 'lots-table-container', 'lots-filters',
        new_url_name='check-in', new_label='Check in',
        default_sort='received_date', default_sort_dir='desc',
    ),
    'sales-customers': TableListMeta(
        'sales-customers-table', 'customers-table-container', 'customers-filters',
        new_url_name='customer-create', new_label='Customer',
        default_sort='name', allow_delete=True, delete_url_name='customer-delete',
    ),
    'sales-orders': TableListMeta(
        'sales-orders-table', 'orders-table-container', 'orders-filters',
        new_url_name='sales-order-create', new_label='Order',
        default_sort='order_date', default_sort_dir='desc',
    ),
    'quality-vendors': TableListMeta(
        'quality-vendors-table', 'vendors-table-container', 'vendors-filters',
        new_url_name='vendor-create', new_label='Vendor',
        default_sort='name', allow_delete=True, delete_url_name='vendor-delete',
    ),
    'production-batches': TableListMeta(
        'production-batches-table', 'batches-table-container', 'batches-filters',
        new_url_name='repack-batch-create', new_label='Repack batch',
        default_sort='production_date', default_sort_dir='desc',
    ),
    'finance-invoices': TableListMeta(
        'finance-invoices-table', 'invoices-table-container', 'invoices-filters',
        new_url_name='invoice-create', new_label='Invoice',
        default_sort='invoice_date', default_sort_dir='desc',
        allow_delete=True, delete_url_name='invoice-delete',
    ),
    'finance-journal-entries': TableListMeta(
        'finance-journal-entries-table', 'je-table-container', 'je-filters',
        new_url_name='journal-entry-create', new_label='Journal entry',
        default_sort='entry_date', default_sort_dir='desc',
    ),
    'finance-fiscal-periods': TableListMeta(
        'finance-fiscal-periods-table', 'fp-table-container', 'fp-filters',
        new_url_name='fiscal-period-create', new_label='Fiscal period',
        default_sort='start_date', default_sort_dir='desc',
        allow_delete=True, delete_url_name='fiscal-period-delete',
    ),
    'finance-bank-reconciliation': TableListMeta(
        'finance-bank-reconciliation-table', 'br-table-container', 'br-filters',
        new_url_name='bank-reconciliation-create', new_label='Reconciliation',
        default_sort='statement_date', default_sort_dir='desc',
        allow_delete=True, delete_url_name='bank-reconciliation-delete',
    ),
    'finance-pricing': TableListMeta(
        'finance-pricing-table', 'pricing-table-container', 'pricing-filters',
        new_url_name='customer-pricing-create', new_label='Pricing row',
        default_sort='customer', allow_delete=True, delete_url_name='customer-pricing-delete',
    ),
    'finance-cost-master': TableListMeta(
        'finance-cost-master-table', 'cm-table-container', 'cm-filters',
        new_url_name='cost-master-create', new_label='Cost master row',
        default_sort='wwi_product_code', allow_delete=True, delete_url_name='cost-master-delete',
    ),
    'finance-general-ledger': TableListMeta(
        'finance-general-ledger-table', 'gl-table-container', 'gl-filters',
        new_url_name='journal-entry-create', new_label='Journal entry',
        default_sort='entry_date', default_sort_dir='desc',
    ),
    'finance-receivable': TableListMeta(
        'finance-receivable-table', 'ar-table-container', 'ar-filters',
        new_url_name='record-payment', new_label='Record payment',
        default_sort='due_date',
    ),
    'finance-payable': TableListMeta(
        'finance-payable-table', 'ap-table-container', 'ap-filters',
        new_url_name='po-create', new_label='Purchase order',
        default_sort='due_date',
    ),
    'finance-proforma': TableListMeta(
        'finance-proforma-table', 'pf-table-container', 'pf-filters',
        new_url_name='customer-forecast-create', new_label='Forecast',
        default_sort='forecast_period', default_sort_dir='desc',
        allow_delete=True, delete_url_name='customer-forecast-delete',
    ),
}


def meta_for_page(page_key: str) -> TableListMeta | None:
    return TABLE_LIST_META.get(page_key)
