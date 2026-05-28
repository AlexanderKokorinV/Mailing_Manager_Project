from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import ListView, DetailView, UpdateView, CreateView, DeleteView, TemplateView

from clients.models import Client
from .forms import MailingForm
from .models import Message, Mailing
from .services import execute_mailing

# Create your views here.

# -----CRUD для сообщений
class MessageListView(ListView):
    """Контроллер для списка сообщений"""
    model = Message
    template_name = "mailings/message_list.html"
    context_object_name = "messages"

class MessageDetailView(DetailView):
    """Контроллер для отображения сообщения"""
    model = Message
    template_name = "mailings/message_detail.html"

class MessageCreateView(CreateView):
    """Контроллер для создания сообщения"""
    model = Message
    fields = ["subject", "body"]
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")



class MessageUpdateView(UpdateView):
    """Контроллер для редактирования сообщения"""
    model = Message
    fields = ["subject", "body"]
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

class MessageDeleteView(DeleteView):
    """Контроллер для удаления сообщения"""
    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")


# -----CRUD для рассылок
class MailingListView(ListView):
    """Контроллер для списка рассылок"""
    model = Mailing
    template_name = "mailings/mailing_list.html"
    context_object_name = "mailings"


class MailingDetailView(DetailView):
    """Контроллер для детальной информации о рассылке"""
    model = Mailing
    template_name = "mailings/mailing_detail.html"
    context_object_name = "mailing"

    def get_object(self, queryset=None):
        """Обновление статуса рассылки при просмотре"""
        obj = super().get_object(queryset)
        obj.update_status()
        return obj

class MailingCreateView(CreateView):
    """Контроллер для создания рассылки"""
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

class MailingUpdateView(UpdateView):
    """Контроллер для обновления рассылки"""
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

class MailingDeleteView(DeleteView):
    """Контроллер для удаления рассылки"""
    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")

class HomeView(TemplateView):
    """Контроллер главной страницы со сводной статистикой"""
    template_name = "mailings/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()

        # Общее количество всех созданных рассылок
        context["total_mailings"] = Mailing.objects.count()

        # Количество активных рассылок
        context["active_mailings"] = Mailing.objects.filter(
            start_time__lte=now,
            end_time__gte=now,
            status="Запущена",
        ).count()

        # Количество уникальных получателей
        context["total clients"] = Client.objects.count()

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
            f"Невозможно запустить рассылку. Текущий статус: '{mailing.status}'."
        )

    return redirect("mailings:mailing_detail", pk=pk)







