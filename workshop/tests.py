from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from django.core.management import call_command

from catalog.models import Material
from notifications.models import Notification
from orders.models import Order
from .models import OrderMaterial, ProductionStage, StatusChange
from .services import change_material_stage
from .templatetags.workshop_extras import production_status

User = get_user_model()

class WorkshopTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('setup_groups')

        cls.client_user = User.objects.create_user(
            username='client',
            password='test-password',
        )

        cls.worker = User.objects.create_user(
            username='worker',
            password='test-password',
        )
        workshop_group = Group.objects.get(name="Цех")
        cls.worker.groups.add(workshop_group)

        cls.initial_stage = ProductionStage.objects.get(is_initial=True)
        cls.production_stage = ProductionStage.objects.get(
            is_initial=False,
            is_ready=False,
            is_delivered=False,
        )

        cls.ready_stage = ProductionStage.objects.get(is_ready=True)
        cls.delivered_stage = ProductionStage.objects.get(is_delivered=True)

        cls.material_1 = cls.create_material('TEST-1')
        cls.material_2 = cls.create_material('TEST-2')

        cls.order = Order.objects.create(
            owner=cls.client_user,
            contact_name='Тестов клиент',
            contact_phone='0888123456',
            status='SUBMITTED',
            number='A-2026-TEST-1',
        )

        cls.order_material_1 = OrderMaterial.objects.create(
            order=cls.order,
            material=cls.material_1,
            stage=cls.initial_stage,
        )
        cls.order_material_2 = OrderMaterial.objects.create(
            order=cls.order,
            material=cls.material_2,
            stage=cls.initial_stage,
        )

    @staticmethod
    def create_material(code):
        return Material.objects.create(
            material_type='LPDCH',
            manufacturer='KRONOSPAN',
            decor_code=code,
            decor_name=f'Тестов материал {code}',
            thickness = 18,
            board_length=2800,
            board_width=2070,
        )

    def create_order(self, *, status, number, ready_at=None):
        return Order.objects.create(
            owner=self.client_user,
            contact_name='Тестов клиент',
            contact_phone='0888123456',
            status=status,
            number=number,
            ready_at=ready_at,
        )


    def test_stage_change_creates_history_with_worker(self):
        changed = change_material_stage(
            order_material=self.order_material_1,
            stage=self.production_stage,
            changed_by=self.worker,
            note='Започната обработка.',
        )

        self.assertTrue(changed)

        self.order_material_1.refresh_from_db()
        self.assertEqual(self.order_material_1.stage, self.production_stage)

        history = StatusChange.objects.get(
            order_material=self.order_material_1,
            stage=self.production_stage,
        )

        self.assertEqual(history.changed_by, self.worker)
        self.assertEqual(history.note, 'Започната обработка.')


    def test_order_becomes_ready_and_client_gets_one_notification(self):
        first_change = change_material_stage(
            order_material=self.order_material_1,
            stage=self.ready_stage,
            changed_by=self.worker,
        )

        self.assertTrue(first_change)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.ready_at)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.client_user,
                order=self.order,
            ).count(),
            0,
        )

        second_change = change_material_stage(
            order_material=self.order_material_2,
            stage=self.ready_stage,
            changed_by=self.worker,
        )

        self.assertTrue(second_change)
        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.ready_at)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.client_user,
                order=self.order,
            ).count(),
            1,
        )


    def test_moving_material_back_clears_order_ready_at(self):
        change_material_stage(
            order_material=self.order_material_1,
            stage=self.ready_stage,
            changed_by=self.worker,
        )

        change_material_stage(
            order_material=self.order_material_2,
            stage=self.ready_stage,
            changed_by=self.worker,
        )

        self.order.refresh_from_db()
        self.assertIsNotNone(self.order.ready_at)

        changed = change_material_stage(
            order_material=self.order_material_1,
            stage=self.production_stage,
            changed_by=self.worker,
        )

        self.assertTrue(changed)
        self.order.refresh_from_db()
        self.assertIsNone(self.order.ready_at)


    def test_after_delivered_material_cannot_change_stage(self):
        self.order_material_1.stage = self.delivered_stage
        self.order_material_1.save(update_fields=['stage'])

        changed = change_material_stage(
            order_material=self.order_material_1,
            stage=self.production_stage,
            changed_by=self.worker,
        )

        self.assertFalse(changed)
        self.order_material_1.refresh_from_db()
        self.assertEqual(self.order_material_1.stage, self.delivered_stage)


    def test_only_workshop_worker_can_open_workshop_order_list(self):
        url = reverse('workshop:order-list')

        self.client.force_login(self.client_user)
        client_response = self.client.get(url)

        self.assertEqual(client_response.status_code, 403)

        self.client.force_login(self.worker)
        worker_response = self.client.get(url)
        self.assertEqual(worker_response.status_code, 200)


    def test_production_status_filter(self):
        draft_order = self.create_order(
            status='DRAFT',
            number='A-2026-TEST-2',
        )

        in_progress_order = self.create_order(
            status='SUBMITTED',
            number='A-2026-TEST-3',
        )

        ready_order = self.create_order(
            status='SUBMITTED',
            number='A-2026-TEST-4',
            ready_at=timezone.now(),
        )

        OrderMaterial.objects.create(
            order=ready_order,
            material=self.material_1,
            stage=self.ready_stage,
        )

        delivered_order = self.create_order(
            status='SUBMITTED',
            number='A-2026-TEST-5',
            ready_at=timezone.now(),
        )

        OrderMaterial.objects.create(
            order=delivered_order,
            material=self.material_1,
            stage=self.delivered_stage,
        )

        cases = [
            (draft_order, 'Чернова'),
            (in_progress_order, 'В изпълнение'),
            (ready_order, 'Готова за получаване'),
            (delivered_order, 'Предадена'),
        ]

        for order, expected_status in cases:
            with self.subTest(order=order.number):
                self.assertEqual(production_status(order), expected_status)
