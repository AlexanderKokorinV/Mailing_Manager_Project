from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from clients.models import Client
from mailings.models import Mailing, MailingLog, Message
from mailings.services import execute_mailing
from mailings.tasks import auto_check_mailings

# Create your tests here.

# ----Тестирование валидации----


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


# ----Тестирование функции отправки писем----

User = get_user_model()


class ExecuteMailingTestCase(TestCase):
    """Тестирование функции отправки писем (services.py)"""

    def setUp(self):
        """Подготовка тестовых данных перед каждым тестом"""
        # создание тестового юзера
        self.user = User.objects.create_user(
            email="test@test.com", password="testpassword111"
        )

        # создание тестового шаблона сообщения
        self.message = Message.objects.create(
            subject="Тестовая тема",
            body="Тестовое тело письма",
            owner=self.user,
        )

        # создание тестовых получателей
        self.client1 = Client.objects.create(
            name="Иван Иванович Иванов", email="ivan@test.com", owner=self.user
        )
        self.client2 = Client.objects.create(
            name="Петр Петрович Петров", email="petr@test.com", owner=self.user
        )

    def test_mailing_outside_time_range(self):
        """Проверка инициации: текущее время вне диапазона рассылки"""
        now = timezone.now()

        # инициация рассылки через 1 час
        mailing = Mailing.objects.create(
            start_time=now + timezone.timedelta(hours=1),
            end_time=now + timezone.timedelta(hours=2),
            message=self.message,
            owner=self.user,
        )
        # добавляем получателя
        mailing.recipients.add(self.client1)

        # вызов сервиса
        success, result_message = execute_mailing(mailing)

        # отправка запрещена
        self.assertFalse(success)
        self.assertIn(
            "Ошибка: Текущее время вне разрешенного диапазона рассылки", result_message
        )
        # проверка, что логи в базу не записались
        self.sidebar_log_count = MailingLog.objects.filter(mailing=mailing).count()
        self.assertEqual(self.sidebar_log_count, 0)

    def test_mailing_empty_recipients(self):
        """Проверка запрета отправки при пустом списке получателей"""
        now = timezone.now()
        start_time = now + timezone.timedelta(seconds=30)

        mailing = Mailing.objects.create(
            start_time=start_time,
            end_time=now + timezone.timedelta(hours=1),
            message=self.message,
            owner=self.user,
        )

        # здесь мы не добавляем получателей

        # подменяем текущее время внутри функции, сдвигая его на 1 секунду после старта рассылки
        mock_now = start_time + timezone.timedelta(seconds=1)
        with patch("django.utils.timezone.now", return_value=mock_now):
            success, result_message = execute_mailing(mailing)

        self.assertFalse(success)
        self.assertEqual(result_message, "Ошибка: Список получателей пуст.")

    def test_execute_mailing_success_batch(self):
        """Успешный сценарий: отправка всем клиентам и batch-сохранение логов"""
        now = timezone.now()
        start_time = now + timezone.timedelta(seconds=30)

        mailing = Mailing.objects.create(
            start_time=start_time,
            end_time=now + timezone.timedelta(hours=1),
            message=self.message,
            owner=self.user,
        )
        mailing.recipients.add(self.client1, self.client2)

        # подменяем текущее время внутри функции, сдвигая его на 1 секунду после старта рассылки
        mock_now = start_time + timezone.timedelta(seconds=1)
        with patch("django.utils.timezone.now", return_value=mock_now):
            success, result_message = execute_mailing(mailing)

        # проверка успешного возврата функции
        self.assertTrue(success)
        self.assertIn(
            "Обработка завершена. Успешно отправлено: 2, ошибок: 0", result_message
        )

        # проверка виртуального почтового ящика
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].subject, "Тестовая тема")
        self.assertEqual(mail.outbox[0].to, ["ivan@test.com"])

        # проверка, что в БД создалось ровно 2 лога со статусом "Успешно"
        logs = MailingLog.objects.filter(mailing=mailing)
        self.assertEqual(logs.count(), 2)
        self.assertEqual(logs[0].status, "Успешно")
        self.assertEqual(logs[1].status, "Успешно")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_execute_mailing_with_smtp_error(self):
        """Проверка поведения при ошибках сети"""
        now = timezone.now()
        start_time = now + timezone.timedelta(seconds=30)

        mailing = Mailing.objects.create(
            start_time=start_time,
            end_time=now + timezone.timedelta(hours=1),
            message=self.message,
            owner=self.user,
        )
        mailing.recipients.add(self.client1)

        # подменяем время и принудительно заставляем send_mail выкидывать ошибку сети
        mock_now = start_time + timezone.timedelta(seconds=1)
        with (
            patch("mailings.services.send_mail") as mocked_send_mail,
            patch("django.utils.timezone.now", return_value=mock_now),
        ):

            mocked_send_mail.side_effect = Exception("Connection timed out")
            success, result_message = execute_mailing(mailing)

        # успешное завершение функции (блок try-except)
        self.assertTrue(success)
        self.assertIn(
            "Обработка завершена. Успешно отправлено: 0, ошибок: 1", result_message
        )

        # проверка, что в БД записался лог со статусом "Не успешно" и текстом ошибки
        log = MailingLog.objects.filter(mailing=mailing).first()
        self.assertEqual(log.status, "Не успешно")
        self.assertIn(
            "Ошибка при отправке на ivan@test.com: Connection timed out",
            log.server_response,
        )

    @override_settings(CELERY_TASK_ALWAYS_EAGER=True)
    def test_auto_check_mailings_task(self):
        """Тест фоновой Celery-задачи автоматического поиска и отправки рассылок"""

        now = timezone.now()

        start_time = now + timezone.timedelta(seconds=30)

        mailing = Mailing.objects.create(
            start_time=start_time,
            end_time=now + timezone.timedelta(hours=1),
            message=self.message,
            owner=self.user,
        )
        mailing.recipients.add(self.client1, self.client2)

        mock_now = start_time + timezone.timedelta(seconds=1)

        with (
            patch("django.utils.timezone.now", return_value=mock_now),
            patch("django.utils.timezone.localtime", return_value=mock_now),
        ):

            # вызов фоновой задачи Celery
            auto_check_mailings()

        # проверка, что в ящик пришли 2 письма
        self.assertEqual(len(mail.outbox), 2)

        # рассылка должна принудительно поменять статус на "Завершена"
        mailing.refresh_from_db()  # обновление данных объекта из БД
        self.assertEqual(mailing.status, "Завершена")


# ----Тестирование контроллеров----


class HomeViewTestCase(TestCase):
    """Тестирование контроллеров для mailings"""

    def setUp(self):
        # создание пользователя и авторизация его в виртуальном браузере тестов
        self.user = User.objects.create_user(
            email="client_test@test.com", password="testpassword111"
        )
        self.client.login(email="client_test@test.com", password="testpassword111")

    def test_home_view_authenticated(self):
        """Тест главной страницы"""

        url = reverse("mailings:home")  # проверка urls.py
        response = self.client.get(url)  # проверка views.py

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "mailings/home.html")

    def test_message_list_view(self):
        """Тест страницы списка сообщений"""

        Message.objects.create(
            subject="Тестовая тема",
            body="Тестовое сообщение",
            owner=self.user,
        )

        url = reverse("mailings:message_list")  # проверка urls.py
        response = self.client.get(url)  # проверка views.py

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тестовая тема")
