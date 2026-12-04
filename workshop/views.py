from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin

from django.db.models.deletion import ProtectedError

from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import ProductionStage
from .forms import ProductionStageForm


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
    