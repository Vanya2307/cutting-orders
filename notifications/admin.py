from django.contrib import admin

from .models import Notification

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'order', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__username', 'recipient__email', 'order__number')
    readonly_fields = ('created_at',)
    list_select_related = ('recipient', 'order')

    actions = ('mark_as_read',)

    @admin.action(
        description='Отбележи като прочетени',
        permissions=['change'],
    )
    def mark_as_read(self, request, queryset):
        updated = queryset.filter(is_read=False).update(is_read=True)
        self.message_user(
            request,
            f'Отбелязани като прочетени: {updated}.',
        )