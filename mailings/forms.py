from django import forms
from django.utils import timezone

from mailings.models import Mailing


class MailingForm(forms.ModelForm):
    """Форма для отображения даты и времени"""

    class Meta:
        model = Mailing
        fields = ["start_time", "end_time", "message", "recipients"]

        # Переопределяем виджеты для полей даты и времени
        widgets = {
            "start_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"},
                format="%Y-%m-%dT%H:%M",
            ),
            "end_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"},
                format="%Y-%m-%dT%H:%M",
            ),
            "recipients": forms.CheckboxSelectMultiple(
                attrs={"class": "form-check-input"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["start_time"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["end_time"].input_formats = ["%Y-%m-%dT%H:%M"]

    def clean(self):
        """Валидация всей формы"""
        cleaned_data = super().clean()
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        # start_time не может быть в прошлом
        if start_time and start_time < timezone.now():
            self.add_error(
                "start_time", "Дата начала рассылки не может быть в прошлом."
            )

        # start_time должен быть строго раньше end_time
        if start_time and end_time and start_time >= end_time:
            self.add_error(
                "end_time", "Дата окончания должна быть позже даты начала отправки."
            )

        return cleaned_data
