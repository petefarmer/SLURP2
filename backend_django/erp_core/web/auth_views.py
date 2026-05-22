"""Django template-based password reset (replaces React reset flow)."""

from django.contrib import messages
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import PasswordResetView
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views import View
from django.views.generic import TemplateView

from erp_core.web.views import SlurpLoginRequiredMixin


class SlurpPasswordResetView(PasswordResetView):
    template_name = 'erp_core/password_reset.html'
    email_template_name = 'erp_core/email/password_reset_email.txt'
    subject_template_name = 'erp_core/email/password_reset_subject.txt'
    success_url = reverse_lazy('web:password-reset-sent')


class PasswordResetSentView(TemplateView):
    template_name = 'erp_core/password_reset_sent.html'


class PasswordResetConfirmPageView(View):
    """Confirm token and set a new password (HTML form)."""

    template_name = 'erp_core/password_reset_confirm.html'

    def get(self, request, uidb64, token):
        user = self._get_user(uidb64, token)
        if user is None:
            messages.error(request, 'This reset link is invalid or has expired.')
            return redirect('web:password-reset')
        form = SetPasswordForm(user)
        return render(request, self.template_name, {'form': form, 'validlink': True})

    def post(self, request, uidb64, token):
        user = self._get_user(uidb64, token)
        if user is None:
            messages.error(request, 'This reset link is invalid or has expired.')
            return redirect('web:password-reset')
        form = SetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Password updated. You can log in now.')
            return redirect('web:login')
        return render(request, self.template_name, {'form': form, 'validlink': True})

    @staticmethod
    def _get_user(uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            from django.contrib.auth.models import User

            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return None
        if not default_token_generator.check_token(user, token):
            return None
        return user


class StaffSampleImportView(SlurpLoginRequiredMixin, View):
    """POST: staff-only import of private sample XML (same as legacy API)."""

    def post(self, request):
        if not request.user.is_staff:
            messages.error(request, 'Only staff can import sample data.')
            return redirect(request.META.get('HTTP_REFERER') or reverse('web:dashboard'))
        from erp_core.sample_xml_import import import_private_sample_xml_api

        response = import_private_sample_xml_api(request)
        if response.status_code >= 400:
            import json

            try:
                data = json.loads(response.content)
                err = data.get('error') or data.get('detail') or response.content.decode()
            except Exception:
                err = response.content.decode()[:500]
            messages.error(request, err)
        else:
            import json

            try:
                data = json.loads(response.content)
                msg = data.get('message') or 'Sample import finished.'
            except Exception:
                msg = 'Sample import finished.'
            messages.success(request, msg)
        return redirect(request.META.get('HTTP_REFERER') or reverse('web:dashboard'))
