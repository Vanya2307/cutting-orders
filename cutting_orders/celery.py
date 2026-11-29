import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cutting_orders.settings')

app = Celery('cutting_orders')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()