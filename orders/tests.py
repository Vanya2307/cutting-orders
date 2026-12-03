from django.test import TestCase, override_settings

from datetime import timedelta
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.utils import timezone

from .models import Order
from .tasks import delete_old_excel_files


@override_settings(EXCEL_RETENTION_DAYS=90)
class ExcelCleanupTaskTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username='cleanup_user',
        )


    def setUp(self):
        temporary_media = TemporaryDirectory()
        self.addCleanup(temporary_media.cleanup)

        media_settings = override_settings(
            MEDIA_ROOT=temporary_media.name,
        )
        media_settings.enable()
        self.addCleanup(media_settings.disable)


    def create_order_with_excel(self, age_days, email_sent):
        submitted_at = timezone.now() - timedelta(days=age_days)

        order = Order.objects.create(
            owner=self.user,
            contact_name='Тестов клиент',
            contact_phone='+359888123456',
            contact_email='client@example.com',
            status='SUBMITTED',
            number='A-2026-0001',
            submitted_at=submitted_at,
            workshop_email_sent_at=submitted_at if email_sent else None,
        )

        order.excel_file.save(
            'cleanup-test.xlsx',
            ContentFile(b'Test file content'),
            save=True,
        )

        return order

    def test_deletes_old_excel_after_workshop_email_sent(self):
        order = self.create_order_with_excel(
            age_days=91,
            email_sent=True,
        )
        file_name = order.excel_file.name

        self.assertTrue(order.excel_file.storage.exists(file_name))

        deleted_count = delete_old_excel_files.run()

        order.refresh_from_db()

        self.assertEqual(deleted_count, 1)
        self.assertFalse(order.excel_file)
        self.assertFalse(order.excel_file.storage.exists(file_name))
        self.assertEqual(order.status, 'SUBMITTED')


    def test_keeps_recent_excel(self):
        order = self.create_order_with_excel(
            age_days=30,
            email_sent=True,
        )

        file_name = order.excel_file.name

        deleted_count = delete_old_excel_files.run()

        order.refresh_from_db()

        self.assertEqual(deleted_count, 0)
        self.assertEqual(order.excel_file.name, file_name)
        self.assertTrue(order.excel_file.storage.exists(file_name))


    def test_keeps_old_excel_when_workshop_email_not_sent(self):
        order = self.create_order_with_excel(
            age_days=91,
            email_sent=False,
        )

        file_name = order.excel_file.name
        deleted_count = delete_old_excel_files.run()

        order.refresh_from_db()

        self.assertEqual(deleted_count, 0)
        self.assertEqual(order.excel_file.name, file_name)
        self.assertTrue(order.excel_file.storage.exists(file_name))
