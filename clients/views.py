from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .models import Client


# Create your views here.
@method_decorator(cache_page(60 * 10), name="dispatch")
class ClientListView(LoginRequiredMixin, ListView):
    """Контроллер для отображения списка клиентов"""

    model = Client
    template_name = "clients/client_list.html"
    context_object_name = "clients"

    def get_queryset(self):
        """Менеджеры видят всех клиентов, обычные пользователи — только своих"""
        user = self.request.user
        if user.groups.filter(name="Менеджеры") or user.is_superuser:
            return super().get_queryset()
        return super().get_queryset().filter(owner=user)


class ClientDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    """Контроллер для отображения детальной информации о клиенте"""

    model = Client
    template_name = "clients/client_detail.html"
    context_object_name = "client"

    def test_func(self):
        """Смотреть могут владелец, менеджеры и админы"""
        client = self.get_object()
        user = self.request.user
        return (
            client.owner == user
            or user.groups.filter(name="Менеджеры")
            or user.is_superuser
        )


class ClientCreateView(LoginRequiredMixin, CreateView):
    """Контроллер для добавления нового клиента"""

    model = Client
    fields = ["name", "email", "comment"]
    template_name = "clients/client_form.html"
    success_url = reverse_lazy("clients:client_list")

    def form_valid(self, form):
        """Назначает текущего пользователя владельцем"""
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Контроллер для обновления данных о клиенте"""

    model = Client
    fields = ["name", "email", "comment"]
    template_name = "clients/client_form.html"
    success_url = reverse_lazy("clients:client_list")

    def test_func(self):
        """Редактировать может только владелец"""
        return self.get_object().owner == self.request.user


class ClientDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Контроллер для удаления данных о клиенте"""

    model = Client
    template_name = "clients/client_confirm_delete.html"
    success_url = reverse_lazy("clients:client_list")

    def test_func(self):
        """Удалять может только владелец"""
        return self.get_object().owner == self.request.user
