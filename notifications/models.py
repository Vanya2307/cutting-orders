from django.db import models
from django.conf import settings

class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name='Получател',
    )

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name='Поръчка',
    )

    title = models.CharField(max_length=150, verbose_name='Заглавие')
    message = models.TextField(verbose_name='Съдържание')
    is_read = models.BooleanField(default=False, verbose_name='Прочетено')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Създадено на')

    class Meta:
        ordering = ['-created_at', '-pk']
        verbose_name = 'Съобщение'
        verbose_name_plural = 'Съобщения'

    def __str__(self):
        return self.title