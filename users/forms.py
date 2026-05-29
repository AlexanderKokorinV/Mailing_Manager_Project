from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    UserCreationForm,
)

from users.models import User


class UserRegisterForm(UserCreationForm):
    """Форма регистрации пользователя"""

    class Meta:
        model = User
        fields = ["email"]

        error_messages = {
            "email": {
                "unique": "Пользователь с таким Email уже зарегистрирован.",
            },
        }
        help_texts = {
            "email": "",
        }

    def __init__(self, *args, **kwargs):
        super(UserRegisterForm, self).__init__(*args, **kwargs)
        if "email" in self.fields:
            self.fields["email"].label = "Введите ваш Email"

        self.fields["password1"].label = "Введите пароль"
        self.fields["password1"].help_text = ""

        self.fields["password2"].label = "Подтвердите пароль"
        self.fields["password2"].help_text = ""
        for field_name, field in self.fields.items():
            field.widget.attrs.update(
                {
                    "class": "form-control",
                    "placeholder": field.label,
                }
            )


class UserLoginForm(AuthenticationForm):
    """Форма аутентификации"""

    username = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "Введите ваш Email",
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Введите пароль",
            }
        )
    )


class UserProfileForm(forms.ModelForm):
    """Форма профиля пользователя"""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone_number", "avatar", "country"]

    def __init__(self, *args, **kwargs):
        super(UserProfileForm, self).__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs.update(
                {
                    "class": "form-control",
                }
            )


class UserPasswordResetForm(PasswordResetForm):
    """Форма восстановления пароля"""

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if not User.objects.filter(email__iexact=email, is_active=True).exists():
            raise forms.ValidationError(
                "Пользователь с таким Email не найден или заблокирован."
            )
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "email" in self.fields:
            self.fields["email"].widget.attrs.update(
                {"class": "form-control", "placeholder": "Введите ваш Email"}
            )
