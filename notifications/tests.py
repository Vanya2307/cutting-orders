from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Notification

User = get_user_model()


class NotificationViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_a = User.objects.create_user(
            username='user_a',
            password='testpassword123',
        )
        cls.user_b = User.objects.create_user(
            username='user_b',
            password='testpassword123',
        )

        cls.a_unread_1 = Notification.objects.create(
            recipient=cls.user_a,
            title='Съобщение 1 за A',
            message='Тестово съдържание.',
            is_read=False,
            order=None,
        )
        cls.a_unread_2 = Notification.objects.create(
            recipient=cls.user_a,
            title='Съобщение 2 за A',
            message='Тестово съдържание.',
            is_read=False,
            order=None,
        )
        cls.a_read_1 = Notification.objects.create(
            recipient=cls.user_a,
            title='Прочетено съобщение за A',
            message='Тестово съдържание.',
            is_read=True,
            order=None,
        )

        cls.b_unread_1 = Notification.objects.create(
            recipient=cls.user_b,
            title='Лично съобщение за B',
            message='Тестово съдържание.',
            is_read=False,
            order=None,
        )


    def test_user_a_sees_only_own_messages(self):
        self.client.force_login(self.user_a)

        response = self.client.get(reverse('notifications:list'))

        self.assertEqual(response.status_code, 200)

        notification_ids = [
            notification.pk
            for notification in response.context['notifications']
        ]

        self.assertCountEqual(
            notification_ids,
            [
                self.a_unread_1.pk,
                self.a_unread_2.pk,
                self.a_read_1.pk,
            ],
        )

        self.assertNotContains(response, self.b_unread_1.title)


    def test_notification_filters(self):
        self.client.force_login(self.user_a)
        url = reverse('notifications:list')

        cases = [
            (
                'unread',
                'unread',
                [self.a_unread_1.pk, self.a_unread_2.pk],
            ),
            (
                'read',
                'read',
                [self.a_read_1.pk],
            ),
            (
                'abc',
                'all',
                [
                    self.a_unread_1.pk,
                    self.a_unread_2.pk,
                    self.a_read_1.pk,
                ],
            ),
        ]

        for status, expected_filter, expected_ids in cases:
            with self.subTest(status=status):
                response = self.client.get(url, {'status': status})

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.context['current_filter'],
                    expected_filter,
                )

                notification_ids = [
                    notification.pk
                    for notification in response.context['notifications']
                ]

                self.assertCountEqual(notification_ids, expected_ids)


    def test_notification_counts_ignore_selected_filter(self):
        self.client.force_login(self.user_a)
        url = reverse('notifications:list')

        expected_counts = {
            'total': 3,
            'unread': 2,
            'read': 1,
        }

        for status in ('all', 'unread', 'read'):
            with self.subTest(status=status):
                response = self.client.get(url, {'status': status})

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.context['notification_counts'],
                    expected_counts,
                )


    def test_mark_all_read_affects_only_own_messages(self):
        self.client.force_login(self.user_a)

        response = self.client.post(reverse('notifications:mark-all-read'))

        self.assertRedirects(response, reverse('notifications:list'))

        self.assertEqual(
            Notification.objects.filter(
                recipient=self.user_a,
                is_read=False,
            ).count(),
            0,
        )

        self.assertEqual(
            Notification.objects.filter(
                recipient=self.user_a,
                is_read=True,
            ).count(),
            3,
        )

        self.b_unread_1.refresh_from_db()
        self.assertFalse(self.b_unread_1.is_read)


    def test_user_cannot_delete_another_users_message(self):
        self.client.force_login(self.user_a)

        url = reverse(
            'notifications:delete',
            kwargs={'pk': self.b_unread_1.pk},
        )

        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

        response = self.client.post(url)
        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Notification.objects.filter(
                pk=self.b_unread_1.pk,
            ).exists(),
        )