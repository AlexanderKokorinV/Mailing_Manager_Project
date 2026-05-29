from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from mailings.models import Message, Mailing


# Create your tests here.

class MailingModelTest(TestCase):
    """Проверка, что встроенная валидация в методе clean() модели Mailing
    успешно блокирует создание рассылок с некорректными датами."""
    def setUp(self):
        """Создание базового сообщения для тестов"""
        self.message = Message.objects.create(
            subject="Тест",
            body="Тестовое сообщение",
        )

    def test_start_time_in_past_raises_error(self):
        """Проверка: start_time в прошлом вызывает ошибку ValidationError"""
        past_time = timezone.now() - timezone.timedelta(days=1)
        future_time = timezone.now() + timezone.timedelta(days=1)

        mailing = Mailing(
            start_time=past_time,
            end_time=future_time,
            message=self.message,
        )

        # Ожидаем возбуждение ошибки
        with self.assertRaises(ValidationError):
            mailing.save()

    def test_end_time_before_start_time_raises_error(self):
        """Проверка: end_time раньше start_time вызывает ошибку ValidationError"""
        start_time = timezone.now() + timezone.timedelta(days=2)
        end_time = timezone.now() + timezone.timedelta(days=1)

        mailing = Mailing(
            start_time=start_time,
            end_time=end_time,
            message=self.message,
        )

        # Ожидаем возбуждение ошибки
        with self.assertRaises(ValidationError):
            mailing.save()




