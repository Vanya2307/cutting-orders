from django.urls import path

from .views import MaterialListAPIView, OrderListAPIView, APIRootView

app_name = 'api'

urlpatterns = [
    path('', APIRootView.as_view(), name='root'),
    path('materials/', MaterialListAPIView.as_view(), name='material-list'),
    path('orders/', OrderListAPIView.as_view(), name='order-list'),
]