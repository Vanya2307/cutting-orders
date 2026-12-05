from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin

from django.db.models import Count, Q, Prefetch

from django.db.models.deletion import ProtectedError

from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import CreateView, DeleteView, FormView, ListView, UpdateView, DetailView
from django.utils.functional import cached_property

from .models import ProductionStage, OrderMaterial, StatusChange
from .forms import ProductionStageForm, OrderMaterialStageForm, OrderWorkersForm
from .services import change_material_stage

from orders.models import Order, Detail, OrderDrawing
from orders.views import OrderDrawingDownloadView, OrderExcelDownloadView


class ProductionStageListView(PermissionRequiredMixin, ListView):
    model = ProductionStage
    permission_required = 'workshop.view_productionstage'
    context_object_name = 'stages'
    paginate_by = 10


class ProductionStageCreateView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = ProductionStage
    form_class = ProductionStageForm
    permission_required = 'workshop.add_productionstage'
    success_url = reverse_lazy('workshop:stage-list')
    success_message = 'Етапът на производство е добавен.'


class ProductionStageUpdateView(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = ProductionStage
    form_class = ProductionStageForm
    permission_required = 'workshop.change_productionstage'
    success_url = reverse_lazy('workshop:stage-list')
    success_message = 'Етапът на производство е запазен.'


class ProductionStageDeleteView(PermissionRequiredMixin, DeleteView):
    model = ProductionStage
    permission_required = 'workshop.delete_productionstage'
    success_url = reverse_lazy('workshop:stage-list')

    def form_valid(self, form):
        return self.delete(self.request, *self.args, **self.kwargs)


    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.is_initial:
            messages.error(
                request,
                'Началният етап не може да бъде премахнат.',
            )

            return redirect(self.get_success_url())

        try:
            self.object.delete()

        except ProtectedError:
            messages.error(
                request,
                'Етапът не може да бъде премахнат, защото вече е използван за материали по поръчки.'
            )

        else:
            messages.success(
                request,
                'Етапът е премахнат от списъка.',
            )

        return redirect(self.get_success_url())
    


class WorkshopOrderListView(PermissionRequiredMixin, ListView):
    model = Order
    permission_required = 'orders.view_order'
    context_object_name = 'orders'
    template_name = 'workshop/order_list.html'
    paginate_by = 20

    def get_queryset(self):
        self.stages = list(ProductionStage.objects.all())

        try:
            self.current_stage = int(
                self.request.GET.get('stage', '')
            )

        except ValueError:
            self.current_stage = None

        stage_ids = {stage.pk for stage in self.stages}

        if self.current_stage not in stage_ids:
            self.current_stage = None

        queryset = (
            Order.objects
            .filter(status='SUBMITTED')
            .annotate(
                materials_total=Count('workshop_materials'),
                materials_done=Count(
                    'workshop_materials',
                    filter=(
                        Q(workshop_materials__stage__is_ready=True)
                        | Q(workshop_materials__stage__is_delivered=True)
                    ),
                ),
            )
            .order_by('-submitted_at', '-pk')
        )

        if self.current_stage is not None:
            matching_orders = (
                OrderMaterial.objects
                .filter(stage_id=self.current_stage)
                .order_by()
                .values('order_id')
            )

            queryset = queryset.filter(pk__in=matching_orders)

        return queryset


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['stages'] = self.stages
        context['current_stage'] = self.current_stage
        return context



class WorkshopOrderDetailView(PermissionRequiredMixin, DetailView):
    model = Order
    permission_required = 'orders.view_order'
    context_object_name = 'order'
    template_name = 'workshop/order_detail.html'

    def get_queryset(self):
        status_changes = (
            StatusChange.objects
            .select_related('stage', 'changed_by')
        )

        order_materials = (
            OrderMaterial.objects
            .select_related('material', 'stage')
            .prefetch_related(
                Prefetch(
                    'status_changes',
                    queryset=status_changes,
                ),
            )
        )

        details = (
            Detail.objects
            .select_related('material')
            .prefetch_related('services')
        )

        return (
            Order.objects
            .filter(status='SUBMITTED')
            .prefetch_related(
                'workers',
                'drawings',
                Prefetch(
                    'workshop_materials',
                    queryset=order_materials,
                ),
                Prefetch(
                    'details',
                    queryset=details,
                ),
            )
        )


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order_materials'] = self.object.workshop_materials.all()
        context['details'] = sorted(
            self.object.details.all(),
            key=lambda detail: detail.sort_key(),
        )

        return context



class OrderMaterialStageView(PermissionRequiredMixin, FormView):
    permission_required = 'workshop.change_ordermaterial'
    form_class = OrderMaterialStageForm
    template_name = 'workshop/ordermaterial_form.html'

    @cached_property
    def order_material(self):
        return get_object_or_404(
            OrderMaterial.objects.select_related(
                'order',
                'material',
                'stage',
            ),
            pk=self.kwargs['pk'],
            order__status='SUBMITTED',
        )

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['order_material'] = self.order_material
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order_material'] = self.order_material
        material_snapshot = (
            self.order_material.order.details
            .filter(material_id=self.order_material.material_id)
            .order_by('pk')
            .values_list('material_snapshot', flat=True)
            .first()
        )

        context['material_info'] = (
            material_snapshot or self.order_material.material.to_snapshot()
        )
        return context

    def form_valid(self, form):
        changed = change_material_stage(
            order_material=self.order_material,
            stage=form.cleaned_data['stage'],
            note=form.cleaned_data['note'],
            changed_by=self.request.user,
        )

        if changed:
            messages.success(
                self.request,
                'Етапът е сменен.',
            )

        else:
            messages.info(
                self.request,
                'Етапът не беше променен.',
            )

        return redirect(
            'workshop:order-detail',
            pk=self.order_material.order_id,
        )




class OrderWorkerView(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Order
    form_class = OrderWorkersForm
    permission_required = 'orders.change_order'
    template_name = 'workshop/order_workers_form.html'
    success_message = 'Работниците са запазени.'

    def get_queryset(self):
        return Order.objects.filter(status='SUBMITTED')

    def get_success_url(self):
        return reverse(
            'workshop:order-detail',
            kwargs={'pk': self.object.pk},
        )


class WorkshopDrawingDownloadView(PermissionRequiredMixin, OrderDrawingDownloadView):
    permission_required = 'orders.view_order'

    def get_drawing(self):
        return get_object_or_404(
            OrderDrawing,
            pk=self.kwargs['pk'],
            order_id=self.kwargs['order_pk'],
            order__status='SUBMITTED',
        )


class WorkshopExcelDownloadView(PermissionRequiredMixin, OrderExcelDownloadView):
    permission_required = 'orders.view_order'

    def get_order(self):
        return get_object_or_404(
            Order,
            pk=self.kwargs['order_pk'],
            status='SUBMITTED',
        )
