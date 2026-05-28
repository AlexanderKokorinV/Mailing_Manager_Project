from django import forms

from mailings.models import Mailing


class MailingForm(forms.ModelForm):
    """Форма для отображения даты и времени"""
    class Meta:
        model = Mailing
        fields = ["start_time", "end_time", "message", "recipients"]

        # Переопределяем виджеты для полей даты и времени на HTML5 аналоги
        widgets = {
            "start_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"},
                format="%Y-%m-%dT%H:%M",
            ),
            "end_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["start_time"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["end_time"].input_formats = ["%Y-%m-%dT%H:%M"]