"""Additional Finance module pages (dashboard, GL, reports, pricing, etc.)."""

from django.views.generic import TemplateView

from erp_core.views import FinancialReportsViewSet
from erp_core.web.drf_bridge import call_viewset_list_action
from erp_core.web.list_table import enrich_table_partial_context
from erp_core.web.finance_lists import (
    _list_params,
    search_page_kwargs,
    build_bank_reconciliation_context,
    build_cost_master_context,
    build_finance_overview_snapshot,
    build_fiscal_periods_context,
    build_general_ledger_context,
    build_journal_entries_context,
    build_pricing_context,
    build_proforma_forecast_context,
)
from erp_core.web.finance_reports_data import build_income_statement, build_trial_balance
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


class FinanceDashboardView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_dashboard.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(build_finance_overview_snapshot())
        metrics = call_viewset_list_action(
            FinancialReportsViewSet,
            'dashboard_metrics',
            self.request.user,
            query_params={'months_back': '12'},
        )
        ctx['metrics'] = metrics.data if metrics.status_code == 200 else {}
        return ctx


class FinanceKpisView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_kpis.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        resp = call_viewset_list_action(
            FinancialReportsViewSet,
            'kpis',
            self.request.user,
            query_params={'months_back': self.request.GET.get('months_back', '12')},
        )
        ctx['kpi_data'] = resp.data if resp.status_code == 200 else {}
        return ctx


class FinanceGeneralLedgerView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_general_ledger.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='entry_date', default_dir='desc')
        ctx.update(build_general_ledger_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-general-ledger', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class GeneralLedgerTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/general_ledger_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='entry_date', default_dir='desc')
        ctx.update(build_general_ledger_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-general-ledger', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class FinanceJournalEntriesView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_journal_entries.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = _list_params(self.request, default_sort='entry_date', default_dir='desc')
        ctx.update(build_journal_entries_context(
            search=p['search'],
            status=p['status'],
            page_number=p['page_number'],
            sort_key=p['sort_key'],
            sort_dir=p['sort_dir'],
        ))
        return ctx


class JournalEntriesTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/journal_entries_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = _list_params(self.request, default_sort='entry_date', default_dir='desc')
        ctx.update(build_journal_entries_context(
            search=p['search'],
            status=p['status'],
            page_number=p['page_number'],
            sort_key=p['sort_key'],
            sort_dir=p['sort_dir'],
        ))
        enrich_table_partial_context(
            ctx, page_key='finance-journal-entries', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class FinanceFiscalPeriodsView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_fiscal_periods.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(build_fiscal_periods_context(**search_page_kwargs(self.request, default_sort='start', default_dir='desc')))
        return ctx


class FiscalPeriodsTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/fiscal_periods_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='start', default_dir='desc')
        ctx.update(build_fiscal_periods_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-fiscal-periods', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class FinanceBankReconciliationView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_bank_reconciliation.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(build_bank_reconciliation_context(**search_page_kwargs(self.request)))
        return ctx


class BankReconciliationTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/bank_reconciliation_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='statement_date', default_dir='desc')
        ctx.update(build_bank_reconciliation_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-bank-reconciliation', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class FinancePricingView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_pricing.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(build_pricing_context(**search_page_kwargs(self.request)))
        return ctx


class PricingTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/pricing_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='customer')
        ctx.update(build_pricing_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-pricing', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class FinanceCostMasterView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_cost_master.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(build_cost_master_context(**search_page_kwargs(self.request)))
        return ctx


class CostMasterTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/cost_master_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='wwi_product_code')
        ctx.update(build_cost_master_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-cost-master', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx


class FinanceReportsIndexView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_reports.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['trial_balance'] = build_trial_balance(self.request.GET.get('as_of'))
        return ctx


class FinancePlActualView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_pl_actual.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        fp = self.request.GET.get('fiscal_period_id')
        fp_id = int(fp) if fp and fp.isdigit() else None
        ctx.update(build_income_statement(
            start_date=self.request.GET.get('start_date'),
            end_date=self.request.GET.get('end_date'),
            fiscal_period_id=fp_id,
        ))
        return ctx


class FinancePlProformaView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/finance_pl_proforma.html'
    nav_section = 'finance'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(build_proforma_forecast_context(**search_page_kwargs(self.request)))
        ctx['income_hint'] = build_income_statement()
        return ctx


class ProformaTablePartialView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/partials/proforma_table.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = search_page_kwargs(self.request, default_sort='period', default_dir='desc')
        ctx.update(build_proforma_forecast_context(**p))
        enrich_table_partial_context(
            ctx, page_key='finance-proforma', sort_key=p['sort_key'], sort_dir=p['sort_dir']
        )
        return ctx
