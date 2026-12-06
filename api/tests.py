from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from catalog.models import Material
from orders.models import Order

User = get_user_model()

class APITests(APITestCase):
    def test_materials_are_public_searchable_and_filterable(self):
        for code, name, has_grain in [
            ('0564 PE', 'Бадем', False), 
            ('0190 PE', 'Черно', False), 
            ('5527 SN', 'Каменен Дъб', True),
        ]:
            Material.objects.create(
                material_type='LPDCH',
                manufacturer='KRONOSPAN',
                decor_code=code,
                decor_name=name,
                has_grain=has_grain,
                thickness=18,
                board_length=2800,
                board_width=2070,
            )

        url = reverse('api:material-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 3)

        response = self.client.get(url, {'search': '0564'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['decor_code'], '0564 PE')

        response = self.client.get(url, {'has_grain': 'true'})

        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['decor_code'], '5527 SN')


    def test_orders_require_login_and_show_only_own_orders(self):
        iva = User.objects.create_user(username='iva')
        other_client = User.objects.create_user(username='other_client')

        own_order = Order.objects.create(
            owner=iva,
            contact_name='Ива',
            contact_phone='+359888123451',
        )
        Order.objects.create(
            owner=other_client,
            contact_name='Друг клиент',
            contact_phone='+359888123457',
        )

        url = reverse('api:order-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, 403)

        self.client.force_login(iva)
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        returned_ids = [order['id'] for order in response.data['results']]
        self.assertEqual(returned_ids, [own_order.pk])