"""Template context processors for erp_core."""

from erp_core.web.nav_sidebar import build_sidebar_context
from erp_core.web.user_context import get_role_for_user


def slurp_web(request):
    """Global web UI context (role label, section sidebar)."""
    role = get_role_for_user(request.user)
    url_name = None
    if getattr(request, 'resolver_match', None):
        url_name = request.resolver_match.url_name
    ctx = {
        'erp_role': role,
        'erp_role_display': role.replace('_', ' ').title(),
    }
    if request.user.is_authenticated:
        ctx.update(build_sidebar_context(request.path, url_name))
    else:
        ctx.update({
            'nav_section': '',
            'sidebar_groups': [],
            'sidebar_lists': [],
            'sidebar_actions': [],
            'sidebar_active': '',
            'show_sidebar': False,
        })
    return ctx
