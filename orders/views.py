from functools import partial

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import get_user_model

from pathlib import Path

from django.http import FileResponse, Http404
from django.views import View

from django.views.generic import CreateView, FormView, DetailView, ListView, UpdateView, DeleteView
from .forms import DetailForm, OrderContactForm, OrderDrawingForm, OrderSubmitForm

from .models import Order, Detail, OrderDrawing
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse

from django.db import IntegrityError, transaction
from django.utils import timezone

from catalog.forms import MaterialFilterForm
from catalog.models import Material

from notifications.models import Notification
from notifications.tasks import send_order_to_workshop, send_order_confirmation

from workshop.models import OrderMaterial, ProductionStage, StatusChange

class OrderCreateView(LoginRequiredMixin, CreateView):
    form_class = OrderContactForm
    template_name = 'orders/order_form.html'

    def get_initial(self):
        initial = super().get_initial()

        user = self.request.user
        profile = getattr(user, 'profile', None)

        initial.update(
            {
                'contact_name': user.get_full_name(),
                'contact_phone': profile.phone.removeprefix('+359') if profile else '',
                'contact_email': user.email,
                'contact_company': profile.company if profile else '',

            }
        )

        return initial

    def form_valid(self, form):
        form.instance.owner = self.request.user
        
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'orders:order-detail',
            kwargs={'pk': self.object.pk},
        )

class OrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'orders/order_detail.html'
    context_object_name = 'order'

    def get_queryset(self): 
        return super().get_queryset().filter(owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        orders_details = (
            self.object.details
            .select_related('material')
            .prefetch_related('services')
        )
        context['details'] = sorted(orders_details, key=Detail.sort_key)
        return context

class DraftDetailMixin:
    def get_queryset(self):
        return super().get_queryset().filter(
            order_id=self.kwargs['order_pk'],
            order__owner=self.request.user,
            order__status='DRAFT',
        )


class DraftOrderMixin:
    def dispatch(self, request, *args, **kwargs):
        self.order = get_object_or_404(
            Order,
            pk=kwargs['order_pk'],
            owner=request.user,
            status='DRAFT',
        )
        return super().dispatch(request, *args, **kwargs)


class OrderSubmitView(LoginRequiredMixin, DraftOrderMixin, FormView):
    form_class = OrderSubmitForm
    template_name = 'orders/order_confirm_submit.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['order'] = self.order

        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.order

        context['details'] = (
            self.order.details
            .select_related('material')
            .prefetch_related('services')
            .order_by('material__decor_code', 'material_id', 'pk')
        )

        context['drawing_recommended'] = (
            not self.order.drawings.exists()
            and self.order.details.filter(services__drawing_requirement='RECOMMENDED').exists()
        )
        return context

    def form_valid(self, form):
        submitted_at = timezone.now()
        year = timezone.localtime(submitted_at).year

        try:
            with transaction.atomic():
                updated = Order.objects.filter(
                    pk=self.order.pk,
                    status='DRAFT',
                ).update(
                    status='SUBMITTED',
                    submitted_at=submitted_at,
                )

                if not updated:
                    return redirect('orders:order-detail', pk=self.order.pk)

                self.order.refresh_from_db()
                self.order.number = Order.next_number(year)

                details = list(
                    self.order.details
                    .select_related('material')
                    .prefetch_related('services')
                )

                for detail in details:
                    detail.capture_snapshots()

                Detail.objects.bulk_update(details, ['material_snapshot', 'services_snapshot'])

                self.order.save(update_fields=['number'])

                initial_stage = ProductionStage.objects.get(
                    is_initial=True,
                )

                material_ids = sorted({
                    detail.material_id for detail in details
                })

                for material_id in material_ids:
                    order_material = OrderMaterial.objects.create(
                        order=self.order,
                        material_id=material_id,
                        stage=initial_stage,
                        stage_changed_at=submitted_at,
                    )

                    StatusChange.objects.create(
                        order_material=order_material,
                        stage=initial_stage,
                        changed_by=self.request.user,
                        note='Поръчката е изпратена.',
                    )

                Notification.objects.create(
                    recipient_id=self.order.owner_id,
                    order=self.order,
                    title='Изпратена поръчка',
                    message=(
                        f'Поръчката Ви {self.order.number} '
                        'е изпратена успешно.'
                    ),
                )

                workshop_recipient_ids = (
                    get_user_model().objects
                    .filter(is_active=True, groups__name='Цех')
                    .values_list('pk', flat=True)
                )

                Notification.objects.bulk_create([
                    Notification(
                        recipient_id=recipient_id,
                        order=self.order,
                        title='Нова поръчка',
                        message=(
                            f'Получена е поръчка {self.order.number} '
                            f'от {self.order.contact_name}.'
                        ),
                    )
                    for recipient_id in workshop_recipient_ids
                ])

                transaction.on_commit(
                    partial(send_order_to_workshop.delay, self.order.pk),
                    robust=True,
                )

                transaction.on_commit(
                    partial(send_order_confirmation.delay, self.order.pk),
                    robust=True,
                )

        except ProductionStage.DoesNotExist:
            self.order.refresh_from_db()

            form.add_error(
                None,
                'Поръчката не може да бъде изпратена в момента. '
                'Моля, свържете се с нас.',
            )
            return self.form_invalid(form)

        except IntegrityError:
            self.order.refresh_from_db()

            form.add_error(
                None, 
                'Поръчката не беше изпратена. ' 
                'Моля, опитайте отново.'
            )
            return self.form_invalid(form)

        return redirect('orders:order-detail', pk=self.order.pk)



class MaterialSelectView(LoginRequiredMixin, DraftOrderMixin, ListView):
    model = Material
    template_name = 'orders/material_select.html'
    context_object_name = 'materials'
    paginate_by = 25

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filter_form = MaterialFilterForm(self.request.GET or None)
        material_type = self.request.GET.get('material_type')
        available_materials = queryset
        if material_type in dict(Material.TYPE_CHOICES):
            available_materials = available_materials.filter(material_type=material_type)

        manufacturers = set(
            available_materials
            .order_by()
            .values_list('manufacturer', flat=True)
            .distinct()
        )

        self.filter_form.fields['manufacturer'].choices = [
            ('', 'Всички производители'),
            *[
                (value, label)
                for value, label in Material.MANUFACTURER_CHOICES
                if value in manufacturers
            ]
        ]
        return self.filter_form.filter_queryset(queryset).order_by(
            'material_type',
            'manufacturer',
            'decor_code',
            'thickness',
            'pk',
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.order
        context['filter_form'] = self.filter_form


        return context
    

class DetailCreateView(LoginRequiredMixin, DraftOrderMixin, CreateView):
    model = Detail
    form_class = DetailForm
    template_name = 'orders/detail_form.html'


    def form_valid(self, form):
        form.instance.order = self.order

        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'orders:order-detail',
            kwargs={'pk': self.order.pk},
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.order

        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()

        try:
            material_pk = int(self.request.GET.get('material', ''))
        except (TypeError, ValueError):
            raise Http404('Невалиден материал.')

        material = get_object_or_404(Material, pk=material_pk)
        kwargs['material'] = material

        return kwargs

class DetailUpdateView(LoginRequiredMixin, DraftDetailMixin, UpdateView):
    model = Detail
    form_class = DetailForm
    template_name = 'orders/detail_form.html'


    def get_success_url(self):
        return reverse(
            'orders:order-detail',
            kwargs={'pk': self.object.order_id},
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.object.order

        return context


class DetailDeleteView(LoginRequiredMixin, DraftDetailMixin, DeleteView):
    model = Detail
    template_name = 'orders/detail_confirm_delete.html'

    def get_success_url(self):
        return reverse(
            'orders:order-detail',
            kwargs={'pk': self.object.order_id},
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.object.order

        return context


class OrderDrawingCreateView(LoginRequiredMixin, DraftOrderMixin, CreateView):
    model = OrderDrawing
    form_class = OrderDrawingForm
    template_name = 'orders/order_drawing_form.html'


    def form_valid(self, form):
        form.instance.order = self.order

        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            'orders:order-detail',
            kwargs={'pk': self.order.pk},
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.order

        return context


class OrderDrawingDownloadView(LoginRequiredMixin, View):
    def get_drawing(self):
        return get_object_or_404(
            OrderDrawing,
            pk=self.kwargs['pk'],
            order_id=self.kwargs['order_pk'],
            order__owner=self.request.user,
        )

    
    def get(self, request, order_pk, pk):
        drawing = self.get_drawing()

        return FileResponse(
            drawing.file.open('rb'),
            as_attachment=False,
            filename=Path(drawing.file.name).name,
        )



class OrderDrawingDeleteView(LoginRequiredMixin, DraftDetailMixin, DeleteView):
    model = OrderDrawing
    template_name = 'orders/order_drawing_confirm_delete.html'

    def form_valid(self, form):
        self.object.file.delete(save=False)
        return super().form_valid(form)


    def get_success_url(self):
        return reverse(
            'orders:order-detail',
            kwargs={'pk': self.object.order_id},
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.object.order
        return context


class OrderExcelDownloadView(LoginRequiredMixin, View):
    def get_order(self):
        return get_object_or_404(
            Order,
            pk=self.kwargs['order_pk'],
            owner=self.request.user,
            status='SUBMITTED',
        )

    
    def get(self, request, order_pk):
        order = self.get_order()

        if not order.excel_file:
            raise Http404('Няма генериран Excel файл.')

        return FileResponse(
            order.excel_file.open('rb'),
            as_attachment=True,
            filename=f'{order.number}.xlsx',
        )



class OrderListView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'orders/order_list.html'
    context_object_name = 'orders'
    paginate_by = 20

    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user).order_by('-created_at', '-pk')

