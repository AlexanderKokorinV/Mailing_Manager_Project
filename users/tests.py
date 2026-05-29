from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from mailings.models import Mailing, Message

# Create your tests here.

User = get_user_model()

# ----Тестирование разграничения прав----


class AccessControlTest(TestCase):
    """Тестирование разграничения прав доступа ролей"""

    def setUp(self):
        # создание ролей
        self.user_owner = User.objects.create_user(
            email="owner@test.com", password="testpassword111"
        )
        self.user_other = User.objects.create_user(
            email="other@test.com", password="testpassword111"
        )

        self.manager_user = User.objects.create_user(
            email="manager@test.com", password="testpassword111"
        )
        self.manager_group = Group.objects.create(name="Менеджеры")
        self.manager_user.groups.add(self.manager_group)

        # создание контента владельца
        self.message = Message.objects.create(
            subject="Тест", body="Текст письма", owner=self.user_owner
        )
        self.mailing = Mailing.objects.create(
            start_time=timezone.now() + timezone.timedelta(minutes=5),
            end_time=timezone.now() + timezone.timedelta(hours=1),
            message=self.message,
            owner=self.user_owner,
        )

        def test_other_cannot_edit_mailing(self):
            """Проверка: чужой пользователь получает ошибку 403 при попытке редактирования"""
            self.client.login(email="other@test.com", password="testpassword111")
            url = reverse("mailings:mailing_update", kwargs={"pk": self.mailing.pk})

            response = self.client.get(url)
            self.assertEqual(response.status_code, 403)  # доступ запрещен

        def test_manager_can_view_but_not_edit_mailing(self):
            """Проверка: Менеджер может смотреть, но не может редактировать рассылку"""
            self.client.login(email="manager@test.com", password="testpassword111")

            # просмотр списка разрешен
            list_url = reverse("mailings:mailing_list")
            response_list = self.client.get(list_url)
            self.assertEqual(response_list.status_code, 200)

            # редактировать запрещено
            update_url = reverse(
                "mailings:mailing_update", kwargs={"pk": self.mailing.pk}
            )
            response_update = self.client.get(update_url)
            self.assertEqual(response_update.status_code, 403)


# ----Тестирование контроллеров----


class UserViewTestCase(TestCase):

    def test_login_page_loads(self):
        """Проверка, что страница входа открывается посетителям"""
        url = reverse("users:login")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/login.html")

    def test_register_page_loads(self):
        """Проверка, что страница регистрации открывается посетителям"""
        url = reverse("users:register")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/register.html")
