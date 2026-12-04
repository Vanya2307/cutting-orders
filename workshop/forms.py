from django import forms

from .models import ProductionStage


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