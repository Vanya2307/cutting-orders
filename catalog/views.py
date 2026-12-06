from django.contrib.auth.mixins import PermissionRequiredMixin
from django.http import Http404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from .models import Material, Service
from .forms import MaterialFilterForm, MaterialForm, ServiceForm
from django.urls import reverse_lazy, reverse

from django.db.models import Count
from django.db.models.deletion import ProtectedError

class MaterialListView(ListView):
    model = Material
    template_name = "catalog/material_list.html"
    context_object_name = "materials"

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filter_form = MaterialFilterForm(self.request.GET or None)

        return self.filter_form.filter_queryset(queryset)


class MaterialDetailView(DetailView):
    model = Material
    template_name = "catalog/material_detail.html"
    context_object_name = "material"


class MaterialCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'catalog.add_material'

    model = Material
    form_class = MaterialForm
    template_name = 'catalog/material_form.html'
    success_url = reverse_lazy('catalog:material-list')


class MaterialUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = 'catalog.change_material'

    model = Material
    form_class = MaterialForm
    template_name = 'catalog/material_form.html'

    def get_success_url(self):
        return reverse('catalog:material-detail', kwargs={'pk': self.object.pk})


class MaterialDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'catalog.delete_material'

    model = Material
    template_name = 'catalog/material_confirm_delete.html'
    success_url = reverse_lazy('catalog:material-list')

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            form.add_error(None, 'Този материал не може да бъде изтрит, използва се в заявка.')

            return self.form_invalid(form)


class ServiceListView(ListView):
    model = Service
    template_name = "catalog/service_list.html"
    context_object_name = "services"


class ServiceDetailView(DetailView):
    model = Service
    template_name = "catalog/service_detail.html"
    context_object_name = "service"


class ServiceCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'catalog.add_service'

    model = Service
    form_class = ServiceForm
    template_name = 'catalog/service_form.html'
    success_url = reverse_lazy('catalog:service-list')


class ServiceUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = 'catalog.change_service'

    model = Service
    form_class = ServiceForm
    template_name = 'catalog/service_form.html'

    def get_success_url(self):
        return reverse('catalog:service-detail', kwargs={'pk': self.object.pk})



class ServiceDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'catalog.delete_service'

    model = Service
    template_name = 'catalog/service_confirm_delete.html'
    success_url = reverse_lazy('catalog:service-list')

    def form_valid(self, form):
        if self.object.detail_set.exists():
            form.add_error(
                None,
                'Тази услуга не може да бъде изтрита, защото се използва в заявка.'
            )
            return self.form_invalid(form)

        return super().form_valid(form)



class DecorTypesView(TemplateView):
    template_name = 'catalog/decor_types.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        counts = dict(
            Material.objects
            .order_by()
            .values_list('material_type')
            .annotate(total=Count('pk'))
        )

        context['material_types'] = [
            {'code': code, 'label': label, 'total': counts[code]}
            for code, label in Material.TYPE_CHOICES
            if code in counts
        ]

        return context


class DecorListView(TemplateView):
    template_name = 'catalog/decor_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        material_type = self.kwargs['material_type']
        type_labels = dict(Material.TYPE_CHOICES)

        if material_type not in type_labels:
            raise Http404('Невалиден вид на материал.')

        manufacturer_codes = set(
            Material.objects
            .filter(material_type=material_type)
            .order_by()
            .values_list('manufacturer', flat=True)
        )

        context['material_type'] = material_type
        context['material_type_label'] = type_labels[material_type]
        context['manufacturers'] = [
            (code, label)
            for code, label in Material.MANUFACTURER_CHOICES
            if code in manufacturer_codes
        ]

        return context