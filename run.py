import os
import sys
import subprocess


def main():
    print("Запуск автоматической подготовки проекта Mailing Manager...")

    # Применяем миграции к PostgreSQL
    print("\n[1/3] Проверка и применение миграций базы данных...")
    subprocess.run([sys.executable, "manage.py", "makemigrations"])
    subprocess.run([sys.executable, "manage.py", "migrate"])

    # Создаем таблицу кэша
    print("\n[2/3] Подготовка таблиц кэширования...")
    subprocess.run([sys.executable, "manage.py", "createcachetable"])

    # Запускаем локальный веб-сервер Django
    print("\n[3/3] Запуск локального веб-сервера Django...")
    try:
        subprocess.run([sys.executable, "manage.py", "runserver"])
    except KeyboardInterrupt:
        print("\n Сервер успешно остановлен.")

    # Запускаем Celery в фоновом режиме
    print("\n[4/5] Запуск фонового планировщика автоматических отправок (Celery Beat)...")

    subprocess.Popen([sys.executable, "-m", "celery", "-A", "config", "worker", "--loglevel=info", "-P",
                      "solo"])
    subprocess.Popen([sys.executable, "-m", "celery", "-A", "config", "beat", "--loglevel=info"])

    # Запускаем локальный веб-сервер Django
    print("\n[5/5] Запуск локального веб-сервера Django...")
    try:
        subprocess.run([sys.executable, "manage.py", "runserver"])
    except KeyboardInterrupt:
        print("\nСервер успешно остановлен.")


if __name__ == "__main__":
    main()