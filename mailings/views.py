from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from clients.models import Client

from .forms import MailingForm
from .models import Mailing, MailingLog, Message
from .services import execute_mailing

# Create your views here.


# -----CRUD для сообщений
@method_decorator(cache_page(60 * 10), name="dispatch")
class MessageListView(LoginRequiredMixin, ListView):
    """Контроллер для списка сообщений"""

    model = Message
    template_name = "mailings/message_list.html"
    context_object_name = "messages"

    def get_queryset(self):
        """Менеджеры видят все сообщения, обычные пользователи — только свои"""
        user = self.request.user
        if user.groups.filter(name="Менеджеры").exists() or user.is_superuser:
            return super().get_queryset()
        return super().get_queryset().filter(owner=user)


class MessageDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    """Контроллер для отображения сообщения"""

    model = Message
    template_name = "mailings/message_detail.html"

    def test_func(self):
        """Смотреть могут владелец, менеджеры и админы"""
        message = self.get_object()
        user = self.request.user
        return (
            message.owner == user
            or user.groups.filter(name="Менеджеры").exists()
            or user.is_superuser
        )


class MessageCreateView(LoginRequiredMixin, CreateView):
    """Контроллер для создания сообщения"""

    model = Message
    fields = ["subject", "body"]
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

    def form_valid(self, form):
        """Назначает текущего пользователя владельцем сообщения"""
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Контроллер для редактирования сообщения"""

    model = Message
    fields = ["subject", "body"]
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

    def test_func(self):
        """Редактировать может только владелец"""
        return self.get_object().owner == self.request.user


class MessageDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Контроллер для удаления сообщения"""

    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")

    def test_func(self):
        """Удалять может только владелец"""
        return self.get_object().owner == self.request.user


# -----CRUD для рассылок
class MailingListView(LoginRequiredMixin, ListView):
    """Контроллер для списка рассылок"""

    model = Mailing
    template_name = "mailings/mailing_list.html"
    context_object_name = "mailings"

    def get_queryset(self):
        """Менеджеры видят все рассылки, обычные пользователи — только свои"""
        user = self.request.user
        if user.groups.filter(name="Менеджеры").exists() or user.is_superuser:
            return super().get_queryset()
        return super().get_queryset().filter(owner=user)


class MailingDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    """Контроллер для детальной информации о рассылке"""

    model = Mailing
    template_name = "mailings/mailing_detail.html"
    context_object_name = "mailing"

    def test_func(self):
        """Смотреть могут владелец, менеджеры и админы"""
        mailing = self.get_object()
        user = self.request.user
        return (
            mailing.owner == user
            or user.groups.filter(name="Менеджеры").exists()
            or user.is_superuser
        )

    def get_object(self, queryset=None):
        """Обновление статуса рассылки при просмотре"""
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(LoginRequiredMixin, CreateView):
    """Контроллер для создания рассылки"""

    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def form_valid(self, form):
        """Назначает текущего пользователя владельцем рассылки"""
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Контроллер для обновления рассылки"""

    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def test_func(self):
        """Редактировать может только владелец"""
        return self.get_object().owner == self.request.user


class MailingDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Контроллер для удаления рассылки"""

    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def test_func(self):
        """Удалять может только владелец"""
        return self.get_object().owner == self.request.user


class HomeView(LoginRequiredMixin, TemplateView):
    """Контроллер главной страницы со сводной статистикой"""

    template_name = "mailings/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        now = timezone.now()

        if not user.is_authenticated:
            return context

        if user.groups.filter(name="Менеджеры").exists() or user.is_staff:
            mailings_qs = Mailing.objects.all()
            clients_qs = Client.objects.all()
            logs_qs = MailingLog.objects.all()
        else:
            mailings_qs = Mailing.objects.filter(owner=user)
            clients_qs = Client.objects.filter(owner=user)
            logs_qs = MailingLog.objects.filter(mailing__owner=user)

        context["total_mailings"] = mailings_qs.count()
        context["active_mailings"] = mailings_qs.filter(
            start_time__lte=now, end_time__gte=now, status="Запущена"
        ).count()
        context["total_clients"] = clients_qs.count()

        context["success_logs"] = logs_qs.filter(status="Успешно").count()
        context["failed_logs"] = logs_qs.filter(status="Не успешно").count()

        return context


def trigger_mailing(request, pk):
    """Контроллер-функция для мгновенного запуска рассылки кнопкой из интерфейса"""
    mailing = get_object_or_404(Mailing, pk=pk)

    # Обновляем статус перед отправкой
    mailing.update_status()

    # Отправляем только если рассылка запущена
    if mailing.status == "Запущена":
        success, result_message = execute_mailing(mailing)
        if success:
            messages.success(request, result_message)  # Зеленое плашка успеха
        else:
            messages.error(request, result_message)  # Красная плашка ошибки
    else:
        messages.warning(
            request,
            f"Невозможно запустить рассылку. Текущий статус: '{mailing.status}'.",
        )

    return redirect("mailings:mailing_detail", pk=pk)


def is_manager_check(user):
    """Проверка, что пользователь является менеджером или админом"""
    return user.groups.filter(name="Менеджеры").exists() or user.is_superuser


@user_passes_test(is_manager_check)
def cancel_mailing_by_manager(request, pk):
    """Менеджер принудительно останавливает рассылку"""
    mailing = get_object_or_404(Mailing, pk=pk)
    mailing.status = "Завершена"
    mailing.save(update_fields=["status"])
    return redirect("mailings:mailing_list")
