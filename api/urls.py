from django.urls import path

from .views import MaterialListAPIView, OrderListAPIView

app_name = 'api'

urlpatterns = [
    path('materials/', MaterialListAPIView.as_view(), name='material-list'),
    path('orders/', OrderListAPIView.as_view(), name='order-list'),
]