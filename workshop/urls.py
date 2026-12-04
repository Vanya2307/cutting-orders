from django.urls import path

from .views import (
    ProductionStageCreateView,
    ProductionStageDeleteView,
    ProductionStageListView,
    ProductionStageUpdateView,
)

app_name = 'workshop'

urlpatterns = [
    path('stages/', ProductionStageListView.as_view(), name='stage-list'),
    path('stages/create/', ProductionStageCreateView.as_view(), name='stage-create'),
    path('stages/<int:pk>/edit/', ProductionStageUpdateView.as_view(), name='stage-update'),
    path('stages/<int:pk>/delete/', ProductionStageDeleteView.as_view(), name='stage-delete'),
]