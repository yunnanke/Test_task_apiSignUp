# Test Task: Custom Authentication and Authorization

Проект реализует собственную систему аутентификации и авторизации на Django без использования `django.contrib.auth` и стандартных сессий Django как основы решения.

## Что реализовано

- Регистрация по `email` и паролю с подтверждением пароля.
- Логин по `email` и паролю.
- Logout с деактивацией текущей сессии.
- Просмотр и обновление профиля.
- Мягкое удаление аккаунта через `is_active = False`.
- Собственная таблица `user_sessions` и middleware, которое определяет пользователя по `Authorization: Bearer <token>` или `sessionid` cookie.
- Собственная ролевая модель доступа к ресурсам.
- API для просмотра и изменения правил доступа пользователем с правами администратора.
- Mock API бизнес-ресурсов `products`, `orders`, `stores` для демонстрации 401/403 и owner/all permissions.

## Схема данных

### `roles`

Хранит роли пользователей:

- `admin`
- `manager`
- `user`
- `guest`

### `business_elements`

Описывает ресурсы приложения, к которым применяется авторизация:

- `users`
- `products`
- `orders`
- `stores`
- `access_rules`

### `access_rules`

Связывает роль и ресурс. Для каждой пары задаются флаги:

- `can_read`
- `can_read_all`
- `can_create`
- `can_update`
- `can_update_all`
- `can_delete`
- `can_delete_all`

Логика такая:

- `*_all` даёт доступ ко всем объектам ресурса.
- обычные `read/update/delete` дают доступ только к объектам, владельцем которых является текущий пользователь.

### `user_accounts`

Собственная пользовательская таблица:

- ФИО по частям
- `email`
- `password_hash`
- `role_id`
- `is_active`
- даты создания и обновления

Пароль хранится в формате `pbkdf2_sha256` с солью и числом итераций.

### `user_sessions`

Собственная таблица сессий:

- `user_id`
- `token`
- `created_at`
- `expires_at`
- `is_active`

После логина создаётся запись в этой таблице. Middleware ищет токен в `Bearer`-заголовке или cookie и кладёт пользователя в `request.user`.

## Тестовые пользователи

- `admin@example.com` / `Admin123!`
- `manager@example.com` / `Manager123!`
- `user@example.com` / `User123!`

## Доступы по умолчанию

- `admin`: полный доступ ко всем ресурсам и управлению правилами.
- `manager`: полный доступ к `products`, `orders`, `stores`.
- `user`: работа только со своими `products` и `orders`.
- `guest`: зарезервирован, прав по умолчанию нет.

## API

Swagger UI доступен по адресу:

- `/api/docs/`

OpenAPI schema:

- `/api/schema/`

### Аутентификация

- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `POST /api/auth/logout/`
- `GET /api/auth/profile/`
- `PATCH /api/auth/profile/`
- `DELETE /api/auth/profile/`

### Правила доступа

- `GET /api/access/rules/`
- `PATCH /api/access/rules/<rule_id>/`

### Mock ресурсы

- `GET /api/resources/products/`
- `POST /api/resources/products/`
- `GET /api/resources/products/<id>/`
- `PATCH /api/resources/products/<id>/`
- `DELETE /api/resources/products/<id>/`

Аналогично для:

- `/api/resources/orders/`
- `/api/resources/stores/`

## Коды ответов

- `401` если пользователь не определён.
- `403` если пользователь определён, но доступ запрещён правилами.

## База данных

По умолчанию проект запускается на `sqlite`, чтобы он работал сразу после старта.

Если нужен PostgreSQL, он включается через переменные окружения.

1. Установить драйвер:

```powershell
python -m pip install psycopg[binary]
```

2. Создать файл `.env` рядом с `manage.py` на основе `.env.example`.

Пример:

```env
DJANGO_SECRET_KEY=replace-me
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DB_ENGINE=django.db.backends.postgresql
DB_NAME=test_task
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
```

3. Создать базу данных `test_task` в PostgreSQL.

## Как запустить

```powershell
python manage.py migrate
python manage.py runserver
```

## Что можно показать на защите

- регистрация нового пользователя;
- логин и получение токена;
- запрос ресурса без токена -> `401`;
- запрос чужого ресурса пользователем -> `403`;
- изменение правил доступа администратором через API;
- мягкое удаление аккаунта и невозможность повторного логина.
