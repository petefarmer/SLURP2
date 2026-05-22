"""Left sidebar links per top-level nav section."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from django.urls import NoReverseMatch, reverse


@dataclass(frozen=True)
class SidebarEntry:
    key: str
    label: str
    url_name: str
    group: str = 'list'  # list | action
    query: Optional[str] = None

    def resolve_url(self) -> str:
        try:
            base = reverse(f'web:{self.url_name}')
        except NoReverseMatch:
            return '#'
        if self.query:
            return f'{base}{self.query}'
        return base


@dataclass(frozen=True)
class SidebarGroup:
    label: str
    entries: tuple[SidebarEntry, ...]


SECTION_SIDEBAR: dict[str, list[SidebarEntry]] = {
    'inventory': [
        SidebarEntry('items', 'Items', 'inventory-items'),
        SidebarEntry('lots', 'Lots', 'inventory-lots'),
        SidebarEntry('inv-raw', 'Raw materials table', 'inventory-table', query='?table=raw_material'),
        SidebarEntry('inv-fg', 'Finished goods table', 'inventory-table', query='?table=finished_good'),
        SidebarEntry('purchase-orders', 'Purchase orders', 'purchase-orders'),
        SidebarEntry('check-in', 'Check in', 'check-in', group='action'),
        SidebarEntry('reverse-check-in', 'Reverse check-in', 'reverse-check-in', group='action'),
        SidebarEntry('indirect-checkout', 'Indirect checkout', 'indirect-checkout', group='action'),
        SidebarEntry('item-create', 'Create item', 'item-create', group='action'),
        SidebarEntry('activity-logs', 'Activity logs', 'activity-logs', group='action'),
    ],
    'production': [
        SidebarEntry('batches', 'Batch tickets', 'production-batches'),
        SidebarEntry('repack-create', 'Create repack batch', 'repack-batch-create', group='action'),
    ],
    'quality': [
        SidebarEntry('vendors', 'Vendors', 'quality-vendors'),
        SidebarEntry('vendor-create', 'Create vendor', 'vendor-create', group='action'),
    ],
    'sales': [
        SidebarEntry('orders', 'Sales orders', 'sales-orders'),
        SidebarEntry('customers', 'Customers', 'sales-customers'),
        SidebarEntry('order-create', 'Create order', 'sales-order-create', group='action'),
        SidebarEntry('customer-create', 'Create customer', 'customer-create', group='action'),
    ],
}

FINANCE_SIDEBAR_GROUPS: tuple[SidebarGroup, ...] = (
    SidebarGroup('Overview', (
        SidebarEntry('finance-dashboard', 'Dashboard', 'finance-dashboard'),
        SidebarEntry('finance-kpis', 'KPIs', 'finance-kpis'),
    )),
    SidebarGroup('Accounting', (
        SidebarEntry('general-ledger', 'General Ledger', 'finance-general-ledger'),
        SidebarEntry('journal-entries', 'Journal Entries', 'finance-journal-entries'),
        SidebarEntry('fiscal-periods', 'Fiscal Periods', 'finance-fiscal-periods'),
        SidebarEntry('bank-reconciliation', 'Bank Reconciliation', 'finance-bank-reconciliation'),
        SidebarEntry('journal-entry-create', 'New journal entry', 'journal-entry-create', group='action'),
    )),
    SidebarGroup('Invoicing', (
        SidebarEntry('invoices', 'Invoices', 'finance-invoices'),
        SidebarEntry('receivable', 'Accounts Receivable', 'finance-receivable'),
        SidebarEntry('record-payment', 'Record payment', 'record-payment', group='action'),
    )),
    SidebarGroup('Payables', (
        SidebarEntry('payable', 'Accounts Payable', 'finance-payable'),
    )),
    SidebarGroup('Pricing & cost', (
        SidebarEntry('pricing', 'Pricing Management', 'finance-pricing'),
        SidebarEntry('cost-master', 'Cost Master List', 'finance-cost-master'),
    )),
    SidebarGroup('Reports', (
        SidebarEntry('reports', 'Financial Reports', 'finance-reports'),
        SidebarEntry('pl-actual', 'P&L Actual', 'finance-pl-actual'),
        SidebarEntry('pl-proforma', 'P&L Pro-Forma', 'finance-pl-proforma'),
    )),
)

# Flat finance entries for URL active-key lookup.
FINANCE_SIDEBAR_ENTRIES: tuple[SidebarEntry, ...] = tuple(
    entry for group in FINANCE_SIDEBAR_GROUPS for entry in group.entries
)

URL_NAME_TO_SIDEBAR_KEY: dict[str, str] = {
    'inventory-items-table': 'items',
    'inventory-lots-table': 'lots',
    'lot-detail': 'lots',
    'lot-put-on-hold': 'lots',
    'lot-release-from-hold': 'lots',
    'po-create': 'purchase-orders',
    'po-issue': 'purchase-orders',
    'finance-invoices-table': 'invoices',
    'finance-invoices-aging': 'invoices',
    'invoice-detail': 'invoices',
    'invoice-pdf': 'invoices',
    'invoice-status': 'invoices',
    'finance-receivable-table': 'receivable',
    'finance-payable-table': 'payable',
    'finance-general-ledger-table': 'general-ledger',
    'finance-journal-entries-table': 'journal-entries',
    'finance-fiscal-periods-table': 'fiscal-periods',
    'finance-bank-reconciliation-table': 'bank-reconciliation',
    'finance-pricing-table': 'pricing',
    'finance-cost-master-table': 'cost-master',
    'finance-proforma-table': 'pl-proforma',
    'production-batches-table': 'batches',
    'batch-detail': 'batches',
    'batch-close': 'batches',
    'quality-vendors-table': 'vendors',
    'vendor-detail': 'vendors',
    'vendor-approve': 'vendors',
    'sales-orders-table': 'orders',
    'sales-order-detail': 'orders',
    'sales-order-edit': 'orders',
    'sales-order-allocate': 'orders',
    'sales-order-issue': 'orders',
    'sales-order-allocate-fifo': 'orders',
    'sales-order-drop-ship': 'orders',
    'sales-order-ship': 'orders',
    'sales-order-cancel': 'orders',
    'sales-order-revert': 'orders',
    'sales-customers-table': 'customers',
    'customer-detail': 'customers',
}

SECTION_DEFAULT_URL: dict[str, str] = {
    'inventory': 'inventory-items',
    'finance': 'finance-dashboard',
    'production': 'production-batches',
    'quality': 'quality-vendors',
    'sales': 'sales-orders',
}

PATH_PREFIX_TO_SECTION = (
    ('/inventory', 'inventory'),
    ('/finance', 'finance'),
    ('/production', 'production'),
    ('/quality', 'quality'),
    ('/sales', 'sales'),
)


def nav_section_from_path(path: str) -> str:
    for prefix, section in PATH_PREFIX_TO_SECTION:
        if path == prefix or path.startswith(prefix + '/'):
            return section
    return ''


def sidebar_active_key(url_name: Optional[str]) -> str:
    if not url_name:
        return ''
    if url_name in URL_NAME_TO_SIDEBAR_KEY:
        return URL_NAME_TO_SIDEBAR_KEY[url_name]
    for entries in SECTION_SIDEBAR.values():
        for entry in entries:
            if entry.url_name == url_name:
                return entry.key
    for entry in FINANCE_SIDEBAR_ENTRIES:
        if entry.url_name == url_name:
            return entry.key
    return ''


def _entry_to_item(entry: SidebarEntry, active: str) -> dict:
    return {
        'key': entry.key,
        'label': entry.label,
        'url': entry.resolve_url(),
        'active': entry.key == active,
        'is_action': entry.group == 'action',
    }


def build_sidebar_context(path: str, url_name: Optional[str]) -> dict:
    section = nav_section_from_path(path)
    active = sidebar_active_key(url_name)

    if section == 'finance':
        groups = []
        for group in FINANCE_SIDEBAR_GROUPS:
            groups.append({
                'label': group.label,
                'items': [_entry_to_item(e, active) for e in group.entries],
            })
        return {
            'nav_section': section,
            'sidebar_groups': groups,
            'sidebar_lists': [],
            'sidebar_actions': [],
            'sidebar_active': active,
            'show_sidebar': True,
        }

    lists = []
    actions = []
    for entry in SECTION_SIDEBAR.get(section, []):
        item = _entry_to_item(entry, active)
        if entry.group == 'action':
            actions.append(item)
        else:
            lists.append(item)

    return {
        'nav_section': section,
        'sidebar_groups': [],
        'sidebar_lists': lists,
        'sidebar_actions': actions,
        'sidebar_active': active,
        'show_sidebar': bool(section),
    }
