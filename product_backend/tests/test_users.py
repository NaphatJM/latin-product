from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase

from users.models import User


class UserModelTests(TestCase):
    def test_auth_user_model_is_the_project_model(self):
        self.assertEqual(settings.AUTH_USER_MODEL, 'users.User')
        self.assertIs(get_user_model(), User)

    def test_user_changelist_renders_in_admin(self):
        admin = User.objects.create_superuser(username='admin', password='password')
        self.client.force_login(admin)
        response = self.client.get('/admin/users/user/')
        self.assertEqual(response.status_code, 200)
