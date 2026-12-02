from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import DeleteView, ListView

from .models import Notification

class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    context_object_name = 'notifications'
    paginate_by = 10

    def get_queryset(self):
        queryset = (
            super().get_queryset()
            .filter(recipient=self.request.user)
            .select_related('order')
        )

        self.current_filter = self.request.GET.get('status', 'all')

        if self.current_filter not in ('all', 'unread', 'read'):
            self.current_filter = 'all'

        if self.current_filter == 'unread':
            queryset = queryset.filter(is_read=False)
        elif self.current_filter == 'read':
            queryset = queryset.filter(is_read=True)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['current_filter'] = self.current_filter
        context['notification_counts'] = (
            Notification.objects
            .filter(recipient=self.request.user)
            .aggregate(
                total=Count('pk'),
                unread=Count('pk', filter=Q(is_read=False)),
                read=Count('pk', filter=Q(is_read=True)),
            )
        )

        return context


class NotificationOpenView(LoginRequiredMixin, View):
    def post(self, request, pk):
        notification = get_object_or_404(
            Notification.objects.select_related('order'),
            pk=pk,
            recipient=request.user,
        )

        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=['is_read'])

        if (
            notification.order_id
            and notification.order.owner_id == request.user.pk
        ):
            return redirect(
                'orders:order-detail',
                pk=notification.order_id,
            )

        return redirect('notifications:list')


class NotificationMarkAllReadView(LoginRequiredMixin, View):
    def post(self, request):
        Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        ).update(is_read=True)

        return redirect('notifications:list')


class NotificationDeleteView(LoginRequiredMixin, DeleteView):
    model = Notification
    success_url = reverse_lazy('notifications:list')

    def get_queryset(self):
        return (
            super().get_queryset()
            .filter(recipient=self.request.user)
            .select_related('order')
        )
