from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from mailings.models import Mailing, MailingLog


def execute_mailing(mailing: Mailing) -> tuple[bool, str]:
    """Выполняет отправку писем по рассылке с фиксацией истории попыток через BATCH"""

    now = timezone.now()

    # Проверка, что время инициации рассылки в разрешенном диапазоне
    if not (mailing.start_time <= now <= mailing.end_time):
        error = f"Ошибка: Текущее время вне разрешенного диапазона рассылки ({mailing.start_time.strftime('%d.%m.%Y %H:%M')} - {mailing.end_time.strftime('%d.%m.%Y %H:%M')})."
        return False, error

    recipients = mailing.recipients.all()
    if not recipients.exists():
        return False, "Ошибка: Список получателей пуст."

    success_count = 0
    failed_count = 0

    logs_batch = []

    for client in recipients:
        try:
            result = send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[client.email],
                fail_silently=False,
            )

            if result:
                # Успешная отправка
                logs_batch.append(
                    MailingLog(
                        mailing=mailing,
                        status="Успешно",
                        server_response=f"Письмо успешно отправлено на адрес {client.email}.",
                    )
                )

                success_count += 1
            else:
                # Сервер принял, но не смог отправить
                logs_batch.append(
                    MailingLog(
                        mailing=mailing,
                        status="Не успешно",
                        server_response=f"Сервер отклонил отправку для {client.email} без генерации исключения.",
                    )
                )
                failed_count += 1

        except Exception as e:
            # Перехват любых ошибок
            logs_batch.append(
                MailingLog(
                    mailing=mailing,
                    status="Не успешно",
                    server_response=f"Ошибка при отправке на {client.email}: {str(e)}",
                )
            )
            failed_count += 1

    # Отправляем все накопленные логи в БД одним запросом
    if logs_batch:
        MailingLog.objects.bulk_create(logs_batch)

    # Фиксируем статус в базе данных
    mailing.update_status()

    mailing.status = "Завершена"
    mailing.save(update_fields=["status"])


    return (
        True,
        f"Обработка завершена. Успешно отправлено: {success_count}, ошибок: {failed_count}.",
    )
