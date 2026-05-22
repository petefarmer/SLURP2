"""Shared helpers for the Django web UI."""

from erp_core.models import UserProfile


def get_role_for_user(user) -> str:
    """Return ERP role string for an authenticated user."""
    if not user or not getattr(user, 'is_authenticated', False):
        return 'viewer'
    try:
        profile = user.erp_profile
        return profile.role if profile else 'viewer'
    except UserProfile.DoesNotExist:
        return 'viewer'
    except Exception:
        return 'viewer'


def ensure_user_profile(user) -> UserProfile:
    """Ensure UserProfile exists; default role viewer."""
    profile, _ = UserProfile.objects.get_or_create(user=user, defaults={'role': 'viewer'})
    return profile
