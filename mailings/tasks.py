from celery import shared_task
from django.utils import timezone

from .models import Mailing
from .services import execute_mailing


@shared_task
def auto_check_mailings():
    """Фоновая задача: находит активные рассылки и автоматически отправляет их"""
    now = timezone.localtime(timezone.now())

    # поиск активных рассылок
    active_mailings = Mailing.objects.filter(
        start_time__lte=now, end_time__gte=now
    ).exclude(
        status="Завершена"
    )  # исключаем завершенные

    for mailing in active_mailings:
        # вызов сервисной функции для запуска рассылки
        success, message = execute_mailing(mailing)
