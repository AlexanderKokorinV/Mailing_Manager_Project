from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from clients.models import Client

# Create your tests here.
User = get_user_model()


class ClientViewTestCase(TestCase):
    """Тестирование контроллеров для clients"""

    def setUp(self):
        # создание пользователя и авторизация его в виртуальном браузере тестов
        self.user = User.objects.create_user(
            email="client_test@test.com", password="testpassword111"
        )
        self.client.login(email="client_test@test.com", password="testpassword111")

        # создание одного клиента в базе
        self.test_client = Client.objects.create(
            name="Тестовый клиент", email="test_c@test.com", owner=self.user
        )

    @override_settings(
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}
    )
    def test_client_list_view(self):
        """Тест страницы списка клиентов"""
        url = reverse("clients:client_list")  # проверка urls.py
        response = self.client.get(url)  # проверка views.py

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "clients/client_list.html")
        self.assertContains(response, "Тестовый клиент")

    def test_client_create_view_valid(self):
        """Тест успешного создания клиента через форму"""
        url = reverse("clients:client_create")
        data = {
            "name": "Новый Клиент",
            "email": "new_c@test.com",
            "comment": "Тестовый комментарий",
        }
        response = self.client.post(url, data=data)

        # После успешного создания Django делает редирект (код 302)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Client.objects.filter(email="new_c@test.com").exists())
