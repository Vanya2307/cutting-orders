from django.test import SimpleTestCase, TestCase

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError

from django.urls import reverse

from orders.models import Order
from .models import Profile
from .utils import normalize_phone

User = get_user_model()


class NormalizePhoneTests(SimpleTestCase):
    def test_normalize_phone_accepts_valid_formats(self):
        valid_phones = [
            '0888123456',
            '888123456',
            '+359888123456',
            '(088) 812-34-56',
            '+359 888 123456',
        ]

        for phone in valid_phones:
            with self.subTest(phone=phone):
                self.assertEqual(
                    normalize_phone(phone),
                    '+359888123456',
                )


    def test_normalize_phone_rejects_invalid_formats(self):
        invalid_phones = [
            '',
            '088812345',
            '0288123456',
            'abc',
        ]

        for phone in invalid_phones:
            with self.subTest(phone=phone):
                with self.assertRaises(ValidationError):
                    normalize_phone(phone)


class RegistrationTests(TestCase):
    def test_registration_creates_profile_and_adds_user_to_clients_group(self):
        username = 'new_client_test'

        self.assertFalse(Group.objects.filter(name='Клиенти').exists())

        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': username,
                'first_name': 'Test',
                'last_name': 'Клиент',
                'email': 'new-client@example.com',
                'phone': '0888123451',
                'password1': 'G7!vQ9#pLm2Z',
                'password2': 'G7!vQ9#pLm2Z',
            },
        )

        self.assertRedirects(response, reverse('home'))

        user = User.objects.get(username=username)
        self.assertEqual(user.profile.phone, '+359888123451')
        self.assertTrue(user.groups.filter(name='Клиенти').exists())



class AccountDeleteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='delete_test_user',
            password='test-password-123',
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_account_without_orders_is_deleted_and_user_is_logged_out(self):
        response = self.client.post(
            reverse('accounts:delete'),
            follow=True,
        )

        self.assertEqual(response.redirect_chain, [(reverse('home'), 302)])
        self.assertContains(response, 'Акаунтът е изтрит.')
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_account_with_orders_is_kept_and_error_is_shown(self):
        Order.objects.create(
            owner=self.user,
            contact_name='Тестов клиент',
            contact_phone='0888123451',
        )

        response = self.client.post(
            reverse('accounts:delete'),
            follow=True,
        )

        self.assertEqual(response.redirect_chain, [(reverse('accounts:profile'), 302)])
        self.assertContains(response, 'Акаунтът има поръчки и не може да бъде изтрит')
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.assertEqual(self.client.session.get('_auth_user_id'), str(self.user.pk))

