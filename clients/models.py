from django.db import models

# Create your models here.

class Client(models.Model):
    """Модель для представления клиентов - получателей рассылки"""
    name = models.CharField(max_length=150, verbose_name="Ф.И.О.")
    email = models.CharField(max_length=100, unique=True)
    comment = models.TextField(blank=True, null=True, verbose_name="комментарий")

    class Meta:
        verbose_name = "Получатель рассылки"
        verbose_name_plural = "Получатели рассылок"

    def __str__(self):
        return f"{self.name} {self.email}"
