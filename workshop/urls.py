from django.urls import path

from .views import (
    ProductionStageCreateView,
    ProductionStageDeleteView,
    ProductionStageListView,
    ProductionStageUpdateView,
    WorkshopOrderListView,
    WorkshopOrderDetailView,
    OrderMaterialStageView,
    OrderWorkerView,
    WorkshopDrawingDownloadView,
    WorkshopExcelDownloadView,
)

app_name = 'workshop'

urlpatterns = [
    path('stages/', ProductionStageListView.as_view(), name='stage-list'),
    path('stages/create/', ProductionStageCreateView.as_view(), name='stage-create'),
    path('stages/<int:pk>/edit/', ProductionStageUpdateView.as_view(), name='stage-update'),
    path('stages/<int:pk>/delete/', ProductionStageDeleteView.as_view(), name='stage-delete'),
    path('orders/', WorkshopOrderListView.as_view(), name='order-list'),
    path('orders/<int:pk>/', WorkshopOrderDetailView.as_view(), name='order-detail'),
    path('materials/<int:pk>/stage/', OrderMaterialStageView.as_view(), name='material-stage'),
    path('orders/<int:pk>/workers/', OrderWorkerView.as_view(), name='order-workers'),
    path('orders/<int:order_pk>/excel/', WorkshopExcelDownloadView.as_view(), name='order-excel'),
    path('orders/<int:order_pk>/drawings/<int:pk>/', WorkshopDrawingDownloadView.as_view(), name='drawing-download'),
]