from datetime import timedelta

from celery import shared_task

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Order


@shared_task
def delete_old_excel_files():
    cutoff = timezone.now() - timedelta(
        days=settings.EXCEL_RETENTION_DAYS,
    )

    old_orders = Order.objects.filter(
        status='SUBMITTED',
        submitted_at__lt=cutoff,
        workshop_email_sent_at__isnull=False,
    ).exclude(excel_file='')

    order_ids = list(old_orders.values_list('pk', flat=True))
    deleted_count = 0

    for order_id in order_ids:
        with transaction.atomic():
            order = (
                old_orders
                .select_for_update()
                .filter(pk=order_id)
                .first()
            )

            if order is None:
                continue

            order.excel_file.delete(save=False)
            order.save(update_fields=['excel_file'])

        deleted_count += 1

    return deleted_count