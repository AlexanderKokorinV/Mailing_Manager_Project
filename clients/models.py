import re

from django.core.exceptions import ValidationError
from django.db import models

from config import settings

# Create your models here.


def validate_letters_only(value):
    """Проверка, что ФИО содержит только буквы, пробелы и дефисы"""
    if not re.match(r"^[A-Za-zА-Яа-яЁё\s-]+$", value):
        raise ValidationError(
            "Ф. И. О. должно содержать только буквы, пробелы или дефисы."
        )


class Client(models.Model):
    """Модель для представления клиентов - получателей рассылки"""

    name = models.CharField(
        max_length=150, validators=[validate_letters_only], verbose_name="Ф.И.О."
    )
    email = models.CharField(max_length=100, unique=True)
    comment = models.TextField(blank=True, null=True, verbose_name="комментарий")

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="clients",
        verbose_name="Владелец",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "Получатель рассылки"
        verbose_name_plural = "Получатели рассылок"

    def __str__(self):
        return f"{self.name} {self.email}"
