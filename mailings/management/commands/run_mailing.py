from django.contrib.messages import success
from django.contrib.messages.context_processors import messages
from django.core.management import BaseCommand, CommandError

from mailings.models import Mailing
from mailings.services import execute_mailing


class Command(BaseCommand):
    help = "Запуск конкретной рассылки по её ID через командную строку"

    def add_arguments(self, parser):
        """Добавляем аргумент командной строки — ID рассылки"""
        parser.add_argument("mailing_id", help="ID рассылки, которую нужно запустить", type=int)

    def handle(self, *args, **options):
        mailing_id = options["mailing_id"]

        try:
            mailing = Mailing.objects.get(pk=mailing_id)

        except Mailing.DoesNotExist:
            raise CommandError(f"Рассылка с ID {mailing_id} не найдена.")

        self.stdout.write(f"Инициация рассылки #{mailing_id}...")

        success, message = execute_mailing(mailing)

        if success:
            self.stdout.write(self.style.SUCCESS(message))
        else:
            self.stdout.write(self.style.ERROR(message))