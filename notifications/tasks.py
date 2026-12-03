from io import BytesIO

from celery import shared_task
from django.conf import settings

from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone
from django.urls import reverse

from production.excel import generate_order_excel

from orders.models import Order

from smtplib import SMTPException

@shared_task
def check_worker():
    return 'Celery and Redis are working.'

@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=60, retry_kwargs={'max_retries': 5})
def send_order_to_workshop(order_id):
    saved_file_name = None
    try:
        with transaction.atomic():
            order = Order.objects.select_for_update().get(
                pk=order_id,
                status='SUBMITTED',
            )

            if order.workshop_email_sent_at:
                return 'already_sent'

            if not order.excel_file:
                workbook = generate_order_excel(order)

                with BytesIO() as buffer:
                    workbook.save(buffer)

                    order.excel_file.save(
                        f'{order.number}.xlsx',
                        ContentFile(buffer.getvalue()),
                        save=False,
                    )

                saved_file_name = order.excel_file.name
                order.save(update_fields=['excel_file'])

    except Exception:
        if saved_file_name:
            order.excel_file.storage.delete(saved_file_name)
        raise

    with transaction.atomic():
        order = Order.objects.select_for_update().get(
            pk=order_id,
            status='SUBMITTED',
        )

        if order.workshop_email_sent_at:
            return 'already_sent'

        if not settings.ORDERS_EMAIL:
            raise ImproperlyConfigured('ORDERS_EMAIL is not configured.')

        body = (
            f'Нова поръчка: {order.number}\n\n'
            f'Клиент: {order.contact_name}\n'
            f'Телефон: {order.contact_phone}\n'
            f'Имейл: {order.contact_email or "-"}\n\n'
            'Excel файлът е приложен към писмото.'
        )

        email = EmailMessage(
            subject=f'Нова поръчка {order.number}',
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.ORDERS_EMAIL],
        )

        with order.excel_file.open('rb') as excel:
            email.attach(
                f'{order.number}.xlsx',
                excel.read(),
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet',
            )

        if email.send(using='default') != 1:
            raise RuntimeError('The email backend did not accept the message.')


        order.workshop_email_sent_at = timezone.now()
        order.save(update_fields=['workshop_email_sent_at'])

    return 'sent'


@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=60, retry_kwargs={'max_retries': 5})
def send_order_confirmation(order_id):
    with transaction.atomic():
        order = Order.objects.select_for_update().get(
            pk=order_id,
            status='SUBMITTED',
        )

        if order.confirmation_email_sent_at:
            return 'already_sent'

        recipient_email = (
            order.contact_email.strip() or order.owner.email.strip()
        )

        if not recipient_email:
            raise ValueError('The order has no confirmation email address.')

        order_url = settings.SITE_URL + reverse(
            'orders:order-detail',
            kwargs={'pk': order.pk},
        )

        submitted_at = timezone.localtime(order.submitted_at)
        submitted_date = submitted_at.strftime('%d.%m.%Y %H:%M')

        body = (
            'Здравейте,\n\n'
            f'Поръчката Ви {order.number} е изпратена успешно.\n'
            f'Дата: {submitted_date}\n\n'
            f'Може да прегледате поръчката тук:\n{order_url}\n'
            'Необходим е вход с акаунта, от който е изпратена.\n\n'
            'Онлайн заявки за рязане и кантиране'
        )

        email = EmailMessage(
            subject=f'Потвърждение за поръчката {order.number}',
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email],
            reply_to=[settings.CONTACT_EMAIL] if settings.CONTACT_EMAIL else [],
        )

        if email.send(using='default') != 1:
            raise RuntimeError('The email backend did not accept the message.')

        order.confirmation_email_sent_at = timezone.now()
        order.save(update_fields=['confirmation_email_sent_at'])

    return 'sent'