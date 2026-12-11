from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.test import TestCase


User = get_user_model()


class MockTestCase(TestCase):
    def setUp(self):
        """
        เตรียม client สำหรับทดสอบ
        """
        self.client = Client()

    def test_admin_page_accessible_anonymous(self):
        """
        ทดสอบว่าสามารถเข้าถึงหน้า admin ได้
        """
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)  # redirect เพราะยังไม่ได้ login

    def test_admin_page_accessible_authenticated(self):
        """
        ทดสอบว่าสามารถเข้าถึงหน้า admin ได้
        """
        # สร้าง user สำหรับทดสอบ
        User.objects.create_user(username='testuser', password='testpassword', is_staff=True)
        self.client.login(username='testuser', password='testpassword')
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)

    def test_404_page(self):
        """
        ทดสอบว่าหน้า 404 แสดงผลถูกต้อง
        """
        response = self.client.get('/page-not-exists/')
        self.assertEqual(response.status_code, 404)

    def test_debug_toolbar_available_in_debug(self):
        """
        ทดสอบว่า debug toolbar ทำงานเมื่ออยู่ใน DEBUG mode
        """
        if settings.DEBUG:
            self.assertIn('debug_toolbar', settings.INSTALLED_APPS)
            self.assertIn('debug_toolbar.middleware.DebugToolbarMiddleware', settings.MIDDLEWARE)

    def test_static_files_configured(self):
        """
        ทดสอบว่าการตั้งค่า static files ถูกต้อง
        """
        self.assertEqual(settings.STATIC_URL, '/static/')
        self.assertTrue(len(settings.STATICFILES_DIRS) > 0)

    def test_timezone_settings(self):
        """
        ทดสอบว่าการตั้งค่า timezone ถูกต้อง
        """
        self.assertEqual(settings.TIME_ZONE, 'Asia/Bangkok')
        self.assertFalse(settings.USE_TZ)  # ตามที่ตั้งค่าไว้ในไฟล์ settings
