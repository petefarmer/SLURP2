from django.contrib.auth.models import User
from django.test import TestCase

from erp_core.models import UserProfile
from erp_core.web.user_context import ensure_user_profile, get_role_for_user


class GetRoleForUserTests(TestCase):
    def test_anonymous_returns_viewer(self):
        self.assertEqual(get_role_for_user(None), 'viewer')

    def test_user_without_profile_returns_viewer(self):
        user = User.objects.create_user(username='norole', password='x')
        self.assertEqual(get_role_for_user(user), 'viewer')

    def test_user_with_profile_returns_role(self):
        user = User.objects.create_user(username='adminuser', password='x')
        UserProfile.objects.create(user=user, role='admin')
        self.assertEqual(get_role_for_user(user), 'admin')


class EnsureUserProfileTests(TestCase):
    def test_creates_profile_with_viewer_default(self):
        user = User.objects.create_user(username='newbie', password='x')
        profile = ensure_user_profile(user)
        self.assertEqual(profile.role, 'viewer')
        self.assertTrue(UserProfile.objects.filter(user=user).exists())

    def test_returns_existing_profile(self):
        user = User.objects.create_user(username='existing', password='x')
        UserProfile.objects.create(user=user, role='operator')
        profile = ensure_user_profile(user)
        self.assertEqual(profile.role, 'operator')
