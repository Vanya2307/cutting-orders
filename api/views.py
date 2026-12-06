from rest_framework.authentication import SessionAuthentication
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView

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


class APIRootView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            'materials': reverse('api:material-list', request=request),
            'orders': reverse('api:order-list', request=request),
        })


