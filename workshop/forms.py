from django import forms
from django.forms.models import ModelForm

from .models import ProductionStage

from orders.models import Order


class ProductionStageForm(forms.ModelForm):
    class Meta:
        model = ProductionStage
        fields = [
            'name',
            'position',
            'is_ready',
            'is_delivered',
        ]

        labels = {
            'name': 'Наименование',
            'position': 'Позиция',
            'is_ready': 'Готова за получаване',
            'is_delivered': 'Предадена на клиента',
        }

        help_texts = {
            'name': 'Например: "В производство".',
            'position': 'Етапите са по възходящ ред на номерата.',
            'is_ready': 'Материалът е готов за получаване от клиента.',
            'is_delivered': 'Материалът е предаден на клиента.',
        }

        widgets = {
            'name': forms.TextInput(
                attrs={'class': 'form-control'},
            ),
            'position': forms.NumberInput(
                attrs={'class': 'form-control'},
            ),
            'is_ready': forms.CheckboxInput(
                attrs={'class': 'form-check-input'},
            ),
            'is_delivered': forms.CheckboxInput(
                attrs={'class': 'form-check-input'},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk and (
            self.instance.is_initial
            or self.instance.order_materials.exists()
            or self.instance.status_changes.exists()
        ):
            for field_name in ('is_ready', 'is_delivered'):
                self.fields[field_name].disabled = True
                self.fields[field_name].help_text = (
                    'Тази настройка не може да се променя.'
                )




class OrderMaterialStageForm(forms.Form):
    stage = forms.ModelChoiceField(
        queryset=ProductionStage.objects.all(),
        label='Нов етап',
        empty_label=None,
        widget=forms.Select(
            attrs={'class': 'form-select'},
        ),
    )

    note = forms.CharField(
        label='Вътрешна бележка',
        required=False,
        help_text='Бележката се вижда само от цеха.',
        widget=forms.Textarea(
            attrs={
                'class': 'form-control',
                'rows': 3,
            },
        ),
    )

    def __init__(self, *args, order_material, **kwargs):
        super().__init__(*args, **kwargs)

        self.order_material = order_material
        self.fields['stage'].initial = order_material.stage_id


    def clean_stage(self):
        stage = self.cleaned_data['stage']

        if not self.order_material.stage.is_delivered and stage.pk == self.order_material.stage_id:
            raise forms.ValidationError('Материалът вече е на този етап.')

        return stage

    def clean(self):
        cleaned_data = super().clean()

        if self.order_material.stage.is_delivered:
            raise forms.ValidationError(
                'Материалът е предаден на клиента и етапът му не може да се променя.'
            )

        return cleaned_data



class OrderWorkersForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['workers']
        labels = {
            'workers': 'Работници',
        }

        widgets = {
            'workers': forms.CheckboxSelectMultiple(
                attrs={'class': 'form-check-input'}
            ),
        }


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['workers'].label_from_instance = (
            lambda user: user.get_full_name() or user.username
        )
