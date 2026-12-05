from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from orders.models import Order

from .models import OrderMaterial, StatusChange


@transaction.atomic
def change_material_stage(*, order_material, stage, changed_by, note=''):
    order = (
        Order.objects
        .select_for_update()
        .get(
            pk=order_material.order_id,
            status='SUBMITTED',
        )
    )

    order_material = (
        OrderMaterial.objects
        .select_for_update()
        .get(
            pk=order_material.pk,
            order_id=order.pk,
        )
    )

    if order_material.stage.is_delivered:
        return False

    if order_material.stage_id == stage.pk:
        return False

    changed_at = timezone.now()

    order_material.stage = stage
    order_material.stage_changed_at = changed_at
    order_material.save(
        update_fields=['stage', 'stage_changed_at'],
    )

    StatusChange.objects.create(
        order_material=order_material,
        stage=stage,
        changed_by=changed_by,
        note=note,
    )

    has_unfinished_materials = (
        order.workshop_materials
        .filter(stage__is_ready=False, stage__is_delivered=False)
        .exists()
    )

    if has_unfinished_materials:
        if order.ready_at is not None or order.ready_reminder_sent_at is not None:
            order.ready_at = None
            order.ready_reminder_sent_at = None
            order.save(
                update_fields=[
                    'ready_at',
                    'ready_reminder_sent_at',
                ],
            )

    elif order.ready_at is None:
        order.ready_at = changed_at
        order.ready_reminder_sent_at = None
        order.save(
            update_fields=[
                'ready_at',
                'ready_reminder_sent_at',
            ],
        )

        has_materials_for_collection = (
            order.workshop_materials
            .filter(stage__is_ready=True)
            .exists()
        )

        if has_materials_for_collection:
            Notification.objects.create(
                recipient_id=order.owner_id,
                order=order,
                title='Поръчката е готова за получаване',
                message=(
                    f'Поръчката Ви {order.number} '
                    'е изработена и е готова за получаване.'
                ),
            )

    return True