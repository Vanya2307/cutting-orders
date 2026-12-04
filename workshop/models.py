from django.db import models

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.utils import timezone

from cutting_orders.models import TimeStampedModel


class ProductionStage(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Наименование',
    )

    position = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='Позиция',
    )

    is_initial = models.BooleanField(
        default=False,
        editable=False,
        verbose_name='Начален етап',
    )

    is_ready = models.BooleanField(
        default=False,
        verbose_name='Готова за получаване',
    )

    is_delivered = models.BooleanField(
        default=False,
        verbose_name='Предадена на клиента',
    )


    class Meta:
        ordering = ['position', 'pk']
        verbose_name = 'Производствен етап'
        verbose_name_plural = 'Производствени етапи'
        constraints = [
            models.UniqueConstraint(
                fields=['is_initial'],
                condition=models.Q(is_initial=True),
                name='workshop_one_initial_stage',
                violation_error_message='Може да има само един начален етап.',
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(is_initial=True)
                    | models.Q(is_ready=False, is_delivered=False)
                ),
                name='workshop_initial_not_ready_or_delivered',
                violation_error_message=(
                    'Началният етап не може да е '
                    '"Готова за получаване" или "Предадена на клиента".'
                ),
            ),
            models.CheckConstraint(
                condition=~models.Q(
                    is_ready=True,
                    is_delivered=True,
                ),
                name='workshop_ready_or_delivered',
                violation_error_message=(
                    'Етапът не може едновременно да е '
                    '"Готова за получаване" и "Предадена на клиента".'
                ),
            ),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()

        if self.is_initial and (self.is_ready or self.is_delivered):
            raise ValidationError(
                'Началният етап не може да е '
                '"Готова за получаване" или "Предадена на клиента".'
            )


class OrderMaterial(models.Model):
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='workshop_materials',
        verbose_name='Поръчка',
    )

    material = models.ForeignKey(
        'catalog.Material',
        on_delete=models.PROTECT,
        related_name='order_materials',
        verbose_name='Материал',
    )

    stage = models.ForeignKey(
        'workshop.ProductionStage',
        on_delete=models.PROTECT,
        related_name='order_materials',
        verbose_name='Текущ етап',
    )

    stage_changed_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        verbose_name='Етапът е променен на',
    )


    class Meta:
        ordering = ['order_id', 'material_id']
        verbose_name = 'Материал по поръчка'
        verbose_name_plural = 'Материали по поръчки'
        constraints = [
            models.UniqueConstraint(
                fields=['order', 'material'],
                name='workshop_unique_order_material',
                violation_error_message='Този материал вече е добавен към поръчката.',
            ),
        ]

    def __str__(self):
        return f'{self.order} - {self.material}'


class StatusChange(TimeStampedModel):
    order_material = models.ForeignKey(
        'workshop.OrderMaterial',
        on_delete=models.CASCADE,
        related_name='status_changes',
        verbose_name='Материал по поръчка',
    )

    stage = models.ForeignKey(
        'workshop.ProductionStage',
        on_delete=models.PROTECT,
        related_name='status_changes',
        verbose_name='Етап',
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workshop_status_changes',
        verbose_name='Променено от',
    )

    note = models.TextField(
        blank=True,
        verbose_name='Вътрешна бележка',
    )


    class Meta:
        ordering = ['created_at', 'pk']
        verbose_name = 'Промяна на етап'
        verbose_name_plural = 'Промени на етапи'


    def __str__(self):
        return f'{self.order_material} - {self.stage}'