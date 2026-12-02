from django.urls import path

from .views import NotificationDeleteView, NotificationListView, NotificationMarkAllReadView, NotificationOpenView

app_name = 'notifications'

urlpatterns = [
    path('', NotificationListView.as_view(), name='list'),
    path('read-all/', NotificationMarkAllReadView.as_view(), name='mark-all-read'),
    path('<int:pk>/open/', NotificationOpenView.as_view(), name='open'),
    path('<int:pk>/delete/', NotificationDeleteView.as_view(), name='delete'),
]