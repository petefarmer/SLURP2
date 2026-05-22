"""Production, quality, finance, and misc workflows."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import TemplateView

from erp_core.models import (
    CheckInLog,
    Customer,
    JournalEntry,
    Lot,
    Payment,
    ProductionBatch,
    ProductionLog,
    PurchaseOrderLog,
    Vendor,
)
from erp_core.views import (
    JournalEntryViewSet,
    PaymentViewSet,
    ProductionBatchViewSet,
    VendorViewSet,
)
from erp_core.web.drf_bridge import (
    call_viewset_action,
    call_viewset_create,
    call_viewset_destroy,
    call_viewset_update,
    response_error_message,
)
from erp_core.web.form_utils import post_bool, post_float, post_int
from erp_core.web.views import SlurpLoginRequiredMixin, SlurpWebContextMixin


class RepackBatchCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    """Simplified repack batch (one input lot). Full production batches need more inputs."""

    template_name = 'erp_core/workflows/repack_batch_form.html'
    nav_section = 'production'

    def get(self, request):
        lots = Lot.objects.filter(quantity_remaining__gt=0).select_related('item')[:200]
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'lots': lots,
        })

    def post(self, request):
        lot_id = post_int(request.POST.get('lot_id'))
        qty = post_float(request.POST.get('quantity_used'))
        output_qty = post_float(request.POST.get('quantity_produced'), qty)
        if not lot_id or qty <= 0:
            messages.error(request, 'Select input lot and quantity.')
            return redirect('web:repack-batch-create')
        payload = {
            'batch_type': 'repack',
            'quantity_produced': output_qty,
            'production_date': request.POST.get('production_date') or None,
            'status': 'in_progress',
            'inputs': [{'lot_id': lot_id, 'quantity_used': qty}],
        }
        response = call_viewset_create(ProductionBatchViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:repack-batch-create')
        bn = response.data.get('batch_number', '') if isinstance(response.data, dict) else ''
        messages.success(request, f'Created repack batch {bn}. Close it from batch detail when ready.')
        pk = response.data.get('id') if isinstance(response.data, dict) else None
        if pk:
            return redirect('web:batch-detail', pk=pk)
        return redirect('web:production-batches')


class CloseBatchView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        batch = get_object_or_404(ProductionBatch, pk=pk)
        payload = {
            'status': 'closed',
            'quantity_actual': post_float(request.POST.get('quantity_actual'), batch.quantity_produced),
            'wastes': post_float(request.POST.get('wastes')),
            'spills': post_float(request.POST.get('spills')),
        }
        if request.POST.get('closed_date'):
            payload['closed_date'] = request.POST.get('closed_date')
        response = call_viewset_update(
            ProductionBatchViewSet, request.user, pk, payload, partial=True
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Closed batch {batch.batch_number}.')
        return redirect('web:batch-detail', pk=pk)


class VendorCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/vendor_form.html'
    nav_section = 'quality'

    def get(self, request):
        return render(request, self.template_name, {'nav_section': self.nav_section})

    def post(self, request):
        payload = {
            'name': (request.POST.get('name') or '').strip(),
            'contact_name': (request.POST.get('contact_name') or '').strip(),
            'email': (request.POST.get('email') or '').strip(),
            'phone': (request.POST.get('phone') or '').strip(),
            'payment_terms': (request.POST.get('payment_terms') or '').strip(),
            'approval_status': 'pending',
        }
        response = call_viewset_create(VendorViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:vendor-create')
        messages.success(request, f"Created vendor {payload['name']}.")
        return redirect('web:quality-vendors')


class VendorApproveView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        vendor = get_object_or_404(Vendor, pk=pk)
        response = call_viewset_action(
            VendorViewSet,
            'approve',
            request.user,
            pk=pk,
            data={'approved_by': request.user.username},
        )
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Approved {vendor.name}.')
        return redirect('web:vendor-detail', pk=pk)


class RecordPaymentView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/record_payment.html'
    nav_section = 'finance'

    def get(self, request):
        return render(request, self.template_name, {'nav_section': self.nav_section})

    def post(self, request):
        ptype = request.POST.get('payment_type') or 'ar_payment'
        if ptype == 'ar':
            ptype = 'ar_payment'
        if ptype == 'ap':
            ptype = 'ap_payment'
        payload = {
            'payment_type': ptype,
            'payment_method': request.POST.get('payment_method') or 'check',
            'amount': post_float(request.POST.get('amount')),
            'payment_date': request.POST.get('payment_date'),
            'reference_number': (request.POST.get('reference_number') or '').strip(),
            'notes': (request.POST.get('notes') or '').strip(),
        }
        ar_id = post_int(request.POST.get('ar_entry_id'))
        ap_id = post_int(request.POST.get('ap_entry_id'))
        if ptype == 'ar_payment' and ar_id:
            payload['ar_entry'] = ar_id
        elif ptype == 'ap_payment' and ap_id:
            payload['ap_entry'] = ap_id
        else:
            messages.error(request, 'Select payment type and AR or AP entry id.')
            return redirect('web:record-payment')
        response = call_viewset_create(PaymentViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:record-payment')
        messages.success(request, 'Payment recorded.')
        return redirect('web:finance')


class JournalEntryCreateView(SlurpLoginRequiredMixin, SlurpWebContextMixin, View):
    template_name = 'erp_core/workflows/journal_entry_form.html'
    nav_section = 'finance'

    def _cancel_href(self):
        from django.urls import reverse
        return reverse('web:finance-general-ledger')

    def get(self, request):
        from erp_core.models import Account
        return render(request, self.template_name, {
            'nav_section': self.nav_section,
            'accounts': Account.objects.filter(is_active=True).order_by('account_number')[:200],
            'line_range': range(10),
            'cancel_href': self._cancel_href(),
        })

    def post(self, request):
        lines = []
        for i in range(10):
            acc = post_int(request.POST.get(f'line_{i}_account'))
            amt = post_float(request.POST.get(f'line_{i}_amount'))
            dc = request.POST.get(f'line_{i}_dc')
            if acc and amt > 0 and dc in ('debit', 'credit'):
                lines.append({
                    'account': acc,
                    'debit_credit': dc,
                    'amount': amt,
                    'description': (request.POST.get(f'line_{i}_desc') or '').strip(),
                })
        if len(lines) < 2:
            messages.error(request, 'Add at least two journal lines.')
            return redirect('web:journal-entry-create')
        payload = {
            'entry_date': request.POST.get('entry_date'),
            'description': (request.POST.get('description') or '').strip() or 'Manual entry',
            'reference_number': (request.POST.get('reference_number') or '').strip() or None,
            'reference_type': 'manual',
            'lines': lines,
        }
        response = call_viewset_create(JournalEntryViewSet, request.user, payload)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
            return redirect('web:journal-entry-create')
        je_id = response.data.get('id') if isinstance(response.data, dict) else None
        entry_number = ''
        if isinstance(response.data, dict):
            entry_number = response.data.get('entry_number', '')
        if je_id and post_bool(request.POST.get('post_entry')):
            post_resp = call_viewset_action(
                JournalEntryViewSet, 'post', request.user, pk=je_id, data={}
            )
            if post_resp.status_code >= 400:
                messages.warning(
                    request,
                    f'Entry {entry_number} saved as draft but not posted: '
                    f'{response_error_message(post_resp)}',
                )
                return redirect('web:finance-journal-entries')
            messages.success(request, f'Journal entry {entry_number} posted to the general ledger.')
            return redirect('web:finance-general-ledger')
        messages.success(request, f'Journal entry {entry_number} saved as draft.')
        return redirect('web:finance-journal-entries')


class JournalEntryPostView(SlurpLoginRequiredMixin, View):
    """Post a draft journal entry to the GL."""

    def post(self, request, pk):
        entry = get_object_or_404(JournalEntry, pk=pk)
        response = call_viewset_action(JournalEntryViewSet, 'post', request.user, pk=pk, data={})
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Posted {entry.entry_number} to the general ledger.')
        next_url = request.POST.get('next') or request.GET.get('next')
        if next_url:
            return redirect(next_url)
        return redirect('web:finance-journal-entries')


class JournalEntryDeleteView(SlurpLoginRequiredMixin, View):
    def post(self, request, pk):
        entry = get_object_or_404(JournalEntry, pk=pk)
        if entry.status != 'draft':
            messages.error(request, 'Only draft journal entries can be deleted.')
            return redirect('web:finance-journal-entries')
        response = call_viewset_destroy(JournalEntryViewSet, request.user, pk)
        if response.status_code >= 400:
            messages.error(request, response_error_message(response))
        else:
            messages.success(request, f'Deleted draft entry {entry.entry_number}.')
        return redirect('web:finance-journal-entries')


class ActivityLogsView(SlurpLoginRequiredMixin, SlurpWebContextMixin, TemplateView):
    template_name = 'erp_core/workflows/activity_logs.html'
    nav_section = 'inventory'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        log_type = self.request.GET.get('type', 'checkin')
        if log_type == 'checkin':
            ctx['logs'] = CheckInLog.objects.order_by('-id')[:100]
            ctx['title'] = 'Check-in logs'
        elif log_type == 'production':
            ctx['logs'] = ProductionLog.objects.order_by('-logged_at')[:100]
            ctx['title'] = 'Production logs'
        elif log_type == 'po':
            ctx['logs'] = PurchaseOrderLog.objects.order_by('-logged_at')[:100]
            ctx['title'] = 'PO logs'
        else:
            ctx['logs'] = []
            ctx['title'] = 'Logs'
        ctx['log_type'] = log_type
        return ctx
