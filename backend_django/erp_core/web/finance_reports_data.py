"""Financial report data for Django web (mirrors FinancialReportsViewSet logic)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from django.utils.dateparse import parse_date

from erp_core.models import Account, AccountBalance, FiscalPeriod, GeneralLedgerEntry


def _account_balance_from_gl(account: Account, as_of: date | None) -> tuple[float, float, float]:
    entries = GeneralLedgerEntry.objects.filter(account=account)
    if as_of:
        entries = entries.filter(entry_date__lte=as_of)
    total_debits = sum(e.amount for e in entries.filter(debit_credit='debit'))
    total_credits = sum(e.amount for e in entries.filter(debit_credit='credit'))
    if account.account_type in ('asset', 'expense'):
        balance = total_debits - total_credits
    else:
        balance = total_credits - total_debits
    return total_debits, total_credits, balance


def build_income_statement(
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    fiscal_period_id: int | None = None,
) -> dict[str, Any]:
    if fiscal_period_id:
        try:
            fp = FiscalPeriod.objects.get(pk=fiscal_period_id)
            start_date = fp.start_date.isoformat()
            end_date = fp.end_date.isoformat()
        except FiscalPeriod.DoesNotExist:
            pass

    if not start_date or not end_date:
        end = date.today()
        start = end - timedelta(days=30)
        start_date = start.isoformat()
        end_date = end.isoformat()

    start = parse_date(start_date)
    end = parse_date(end_date)
    revenues = []
    expenses = []

    for account in Account.objects.filter(is_active=True, account_type='revenue').order_by('account_number'):
        if fiscal_period_id:
            ab = AccountBalance.objects.filter(account=account, fiscal_period_id=fiscal_period_id).first()
            balance = (ab.period_credits - ab.period_debits) if ab else 0.0
        elif start and end:
            entries = GeneralLedgerEntry.objects.filter(
                account=account, entry_date__gte=start, entry_date__lte=end
            )
            deb = sum(e.amount for e in entries.filter(debit_credit='debit'))
            cred = sum(e.amount for e in entries.filter(debit_credit='credit'))
            balance = cred - deb
        else:
            balance = 0.0
        if abs(balance) > 0.01:
            revenues.append({
                'account_number': account.account_number,
                'account_name': account.name,
                'amount': balance,
            })

    for account in Account.objects.filter(is_active=True, account_type='expense').order_by('account_number'):
        if fiscal_period_id:
            ab = AccountBalance.objects.filter(account=account, fiscal_period_id=fiscal_period_id).first()
            balance = (ab.period_debits - ab.period_credits) if ab else 0.0
        elif start and end:
            entries = GeneralLedgerEntry.objects.filter(
                account=account, entry_date__gte=start, entry_date__lte=end
            )
            deb = sum(e.amount for e in entries.filter(debit_credit='debit'))
            cred = sum(e.amount for e in entries.filter(debit_credit='credit'))
            balance = deb - cred
        else:
            balance = 0.0
        if abs(balance) > 0.01:
            expenses.append({
                'account_number': account.account_number,
                'account_name': account.name,
                'amount': balance,
            })

    total_revenue = sum(r['amount'] for r in revenues)
    total_expenses = sum(e['amount'] for e in expenses)
    return {
        'start_date': start_date,
        'end_date': end_date,
        'fiscal_period_id': fiscal_period_id,
        'revenues': revenues,
        'expenses': expenses,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_income': total_revenue - total_expenses,
        'fiscal_periods': FiscalPeriod.objects.order_by('-start_date')[:24],
    }


def build_trial_balance(as_of_date: str | None = None) -> dict[str, Any]:
    if not as_of_date:
        as_of_date = date.today().isoformat()
    as_of = parse_date(as_of_date)
    rows = []
    for account in Account.objects.filter(is_active=True).order_by('account_number'):
        _, _, balance = _account_balance_from_gl(account, as_of)
        if abs(balance) < 0.01:
            continue
        rows.append({
            'account_number': account.account_number,
            'account_name': account.name,
            'account_type': account.account_type,
            'balance': balance,
        })
    return {'as_of_date': as_of_date, 'accounts': rows}
