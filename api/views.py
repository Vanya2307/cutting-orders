from rest_framework.authentication import SessionAuthentication
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.filters import SearchFilter

from catalog.models import Material
from orders.models import Order
from .serializers import MaterialSerializer, OrderSerializer

class MaterialListAPIView(ListAPIView):
    serializer_class = MaterialSerializer
    permission_classes = [AllowAny]
    queryset = Material.objects.order_by('material_type', 'decor_code', 'pk')
    filter_backends = [SearchFilter]
    search_fields = ['decor_code', 'decor_name']


class OrderListAPIView(ListAPIView):
    serializer_class = OrderSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(owner=self.request.user).order_by(
            '-created_at', '-pk',
        )


