from rest_framework import serializers

from catalog.models import Material
from orders.models import Order
from workshop.templatetags.workshop_extras import production_status

class MaterialSerializer(serializers.ModelSerializer):
    material_type = serializers.CharField(
        source='get_material_type_display',
        read_only=True,
    )
    manufacturer = serializers.CharField(
        source='get_manufacturer_display',
        read_only=True,
    )

    class Meta:
        model = Material
        fields = [
            'id',
            'material_type',
            'manufacturer',
            'decor_code',
            'decor_name',
            'thickness',
            'board_length',
            'board_width',
            'has_grain',
        ]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id',
            'number',
            'created_at',
            'submitted_at',
            'status',
        ]
        read_only_fields = fields

    def get_status(self, order):
        return production_status(order)