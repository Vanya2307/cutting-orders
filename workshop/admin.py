from django.contrib import admin

from django.core.exceptions import PermissionDenied

from .forms import ProductionStageForm
from .models import ProductionStage, StatusChange, OrderMaterial


@admin.register(ProductionStage)
class ProductionStageAdmin(admin.ModelAdmin):
    form = ProductionStageForm

    list_display = (
        'position',
        'name',
        'is_initial',
        'is_ready',
        'is_delivered',
    )

    list_filter = (
        'is_initial',
        'is_ready',
        'is_delivered',
    )

    search_fields = ('name',)
    readonly_fields = ('is_initial',)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_initial:
            return False

        return super().has_delete_permission(request, obj)

    def delete_model(self, request, obj):
        if obj.is_initial:
            raise PermissionDenied(
                'Началният етап не може да бъде премахнат.'
            )

        super().delete_model(request, obj)


    def delete_queryset(self, request, queryset):
        if queryset.filter(is_initial=True).exists():
            raise PermissionDenied(
                'Началният етап не може да бъде премахнат.'
            )

        super().delete_queryset(request, queryset)




class StatusChangeInline(admin.TabularInline):
    model = StatusChange
    extra = 0
    can_delete = False
    readonly_fields = (
        'stage',
        'changed_by',
        'note',
        'created_at',
    )

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return (
            super().get_queryset(request)
            .select_related('stage', 'changed_by')
        )


@admin.register(OrderMaterial)
class OrderMaterialAdmin(admin.ModelAdmin):
    list_display = (
        'order',
        'material',
        'stage',
        'stage_changed_at',
    )
    list_filter = ('stage',)
    search_fields = (
        'order__number',
        'material__decor_code',
    )
    list_select_related = (
        'order',
        'material',
        'stage',
    )
    readonly_fields = (
        'order',
        'material',
        'stage',
        'stage_changed_at',
    )
    inlines = [StatusChangeInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StatusChange)
class StatusChangeAdmin(admin.ModelAdmin):
    list_display = (
        'order_material',
        'stage',
        'changed_by',
        'created_at',
    )
    list_filter = ('stage',)
    list_select_related = (
        'order_material__order',
        'order_material__material',
        'stage',
        'changed_by',
    )
    readonly_fields = (
        'order_material',
        'stage',
        'changed_by',
        'note',
        'created_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False