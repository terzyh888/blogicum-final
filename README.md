# Блогикум. Часть 3. Формы

В `blogicum/` находится Django-приложение с регистрацией, профилями пользователей, публикациями с изображениями и комментариями. Автор может редактировать и удалять свои записи, видеть отложенные и снятые с публикации посты. На главной странице, в категориях и профилях работает пагинация по 10 публикаций.

Исходные шаблоны из `templates/` скопированы в `blogicum/templates/` без изменений. Подключены страницы ошибок 403 CSRF, 404 и 500, стандартные формы входа, смены и восстановления пароля. Письма сохраняются локально в `blogicum/sent_emails/`, загруженные изображения — в `blogicum/media/`; эти директории исключены из Git.

Используйте Python 3.12 и зависимости из `requirements.txt` (Django 5.1.1). Создайте окружение: `python3.12 -m venv venv` на macOS/Linux или `py -3.12 -m venv venv` на Windows. После активации проверьте `python --version` и выполните `python -m pip install -r requirements.txt`.

Перед запуском выполните `python blogicum/manage.py migrate`. При желании загрузите фикстуры: `python blogicum/manage.py loaddata db.json`. Запуск проекта: `python blogicum/manage.py runserver`.

Проверки: `python -m pytest`, `python -m flake8 blogicum`, `python blogicum/manage.py check` и `python blogicum/manage.py makemigrations --check --dry-run`.
