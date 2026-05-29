from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from clients.models import Client
from config import settings

# Create your models here.


class Message(models.Model):
    """Модель для представления сообщения"""

    subject = models.CharField(max_length=255, verbose_name="Тема письма")
    body = models.TextField(verbose_name="Тело письма")

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="Владелец",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"

    def __str__(self):
        return self.subject


class Mailing(models.Model):
    """Модель для реализации рассылок"""

    STATUS_CHOICES = [
        ("Создана", "Создана"),
        ("Запущена", "Запущена"),
        ("Завершена", "Завершена"),
    ]

    start_time = models.DateTimeField(verbose_name="Дата и время начала отправки")
    end_time = models.DateTimeField(verbose_name="Дата и время окончания отправки")

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="Создана", verbose_name="Статус"
    )

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Сообщение",
    )
    recipients = models.ManyToManyField(
        Client, related_name="mailings", verbose_name="Получатели"
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Владелец",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"

    def clean(self):
        """Валидация дат перед сохранением в базу данных"""
        super().clean()

        # start_time не может быть в прошлом
        if self.start_time and self.start_time < timezone.now():
            raise ValidationError(
                {"start_time": "Дата и время начала отправки не могут быть в прошлом."}
            )

        # start_time должен быть раньше end_time
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError(
                {
                    "end_time": "Дата окончания рассылки должна быть строго позже даты начала."
                }
            )

    def save(self, *args, **kwargs):
        """Переопределяет метод сохранения.
        Если в метод save() передаются конкретные поля для обновления, то валидация дат пропускается
        """
        if "update_fields" not in kwargs:
            self.full_clean()

        super().save(*args, **kwargs)

    def update_status(self):
        """Проверяет текущее время, вычисляет актуальный статус и сохраняет его в БД при изменении"""
        if not self.pk:
            return

        now = timezone.now()
        new_status = self.status

        # Вычисляем новый статус на основе времени
        if now < self.start_time:
            new_status = "Создана"
        elif self.start_time <= now <= self.end_time:
            new_status = "Запущена"
        else:
            new_status = "Завершена"

        if new_status != self.status:
            Mailing.objects.filter(pk=self.pk).update(status=new_status)
            self.status = new_status

    def __str__(self):
        return f"Рассылка #{self.id} ({self.status})"


class MailingLog(models.Model):
    """Модель для отслеживания попыток рассылки"""

    STATUS_CHOICES = [("Успешно", "Успешно"), ("Не успешно", "Не успешно")]

    attempt_time = models.DateTimeField(
        auto_now_add=True, verbose_name="Дата и время попытки"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, verbose_name="Статус"
    )
    server_response = models.TextField(
        blank=True, null=True, verbose_name="Ответ почтового сервера"
    )

    mailing = models.ForeignKey(
        Mailing, on_delete=models.CASCADE, related_name="logs", verbose_name="Рассылка"
    )

    class Meta:
        verbose_name = "Попытка рассылки"
        verbose_name_plural = "Попытки рассылок"
        ordering = ["-attempt_time"]

    def __str__(self):
        return f"Попытка {self.id} -> Рассылка #{self.mailing.id} ({self.status})"
