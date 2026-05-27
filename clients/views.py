from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import Client

# Create your views here.
class ClientListView(ListView):
    """Контроллер для отображения списка клиентов"""
    model = Client
    template_name = "clients/client_list.html"
    context_object_name = "clients"


class ClientDetailView(DetailView):
    """Контроллер для отображения детальной информации о клиенте"""
    model = Client
    template_name = "clients/client_detail.html"
    context_object_name = "client"


class ClientCreateView(CreateView):
    """Контроллер для добавления нового клиента"""
    model = Client
    fields = ["name", "email", "comment"]
    template_name = "clients/client_form.html"
    success_url = reverse_lazy("clients:client_list")


class ClientUpdateView(UpdateView):
    """Контроллер для обновления данных о клиенте"""
    model = Client
    fields = ["name", "email", "comment"]
    template_name = "clients/client_form.html"
    success_url = reverse_lazy("clients:client_list")


class ClientDeleteView(DeleteView):
    """Контроллер для удаления данных о клиенте"""
    model = Client
    template_name = "clients/client_confirm_delete.html"
    success_url = reverse_lazy("clients:client_list")

