# Contacts REST API

Цей проєкт реалізує REST API для зберігання та управління контактами з використанням FastAPI, SQLAlchemy, PostgreSQL та Redis.

## Основні Вимоги

- Python 3.8+
- FastAPI >= 0.100.0
- SQLAlchemy >= 2.0
- PostgreSQL
- Redis (опціонально для кешування)
- Cloudinary (опціонально для завантаження аватарів)

## Функціональність

### Аутентифікація та Безпека
- ✅ Реєстрація користувачів
- ✅ Аутентифікація з JWT токенами
- ✅ Підтвердження email адреси
- ✅ Механізм скидання пароля
- ✅ Хеширование паролів з bcrypt
- ✅ Обмеження кількості запитів (rate limiting)

### Управління Користувачами
- ✅ Ролі користувачів (user, admin)
- ✅ Завантаження аватару (тільки для адміністраторів)
- ✅ Отримання інформації про поточного користувача
- ✅ Кешування користувача в Redis (для оптимізації)

### Управління Контактами
- ✅ CRUD операції над контактами
- ✅ Фільтрація контактів за ім'ям, прізвищем та email
- ✅ Пошук контактів з днями народження в найближчі 7 днів
- ✅ Унікальність email для контактів
- ✅ Доступ до контактів тільки поточного користувача

### Документація
- ✅ Comprehensive docstrings для всіх модулів
- ✅ Sphinx документація
- ✅ Swagger UI для API

### Тестування
- ✅ Unit тести для моделей
- ✅ Integration тести для API маршрутів
- ✅ Покриття >75% за допомогою pytest-cov
- ✅ Mock-ування Redis та Cloudinary

## Встановлення та Запуск

### 1. Клонування та Setup

```bash
# Встановіть залежності
pip install -r requirements.txt

# Скопіюйте файл конфігурації
cp .env.example .env
```

### 2. Налаштування змінних оточення

Відредагуйте файл `.env`:

```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/contacts_db
SECRET_KEY=your-secret-key-min-32-chars
REDIS_URL=redis://localhost:6379/0
CLOUDINARY_URL=cloudinary://api_key:api_secret@cloud_name
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```

### 3. Запуск Docker контейнерів (опціонально)

```bash
docker-compose up -d
```

### 4. Запуск додатку

```bash
uvicorn app.main:app --reload
```

Додаток буде доступен за адресою: `http://127.0.0.1:8000`

## API Документація

### Swagger UI
- Interactive API docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### Sphinx Документація

```bash
cd docs
make html
# Документація буде у docs/_build/html/index.html
```

## Основні Endpoints

### Аутентифікація

| Метод | Endpoint | Опис |
|-------|----------|------|
| POST | `/auth/register` | Реєстрація нового користувача |
| POST | `/auth/login` | Вхід та отримання JWT токену |
| POST | `/auth/verify` | Підтвердження email адреси |
| POST | `/auth/request-password-reset` | Запит на скидання пароля |
| POST | `/auth/reset-password` | Скидання пароля |

### Користувач

| Метод | Endpoint | Опис |
|-------|----------|------|
| GET | `/me` | Отримати інформацію про поточного користувача |
| PATCH | `/users/avatar` | Оновити аватар (тільки адміни) |

### Контакти

| Метод | Endpoint | Опис |
|-------|----------|------|
| POST | `/contacts/` | Створити новий контакт |
| GET | `/contacts/` | Отримати всі контакти з фільтрацією |
| GET | `/contacts/{contact_id}` | Отримати контакт за ID |
| PUT | `/contacts/{contact_id}` | Оновити контакт |
| DELETE | `/contacts/{contact_id}` | Видалити контакт |
| GET | `/contacts/upcoming-birthdays/` | Отримати контакти з днями народження в найближчі 7 днів |

## Приклади Запитів

### Реєстрація

```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "password": "securepassword123"
  }'
```

### Вхід

```bash
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "password": "securepassword123"
  }'
```

### Отримати контакти

```bash
curl -X GET http://127.0.0.1:8000/contacts/ \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Тестування

### Запуск всіх тестів

```bash
pytest
```

### Запуск тестів з покриттям

```bash
pytest --cov=app --cov-report=html
```

### Запуск специфічних тестів

```bash
# Тільки unit тести
pytest tests/test_models.py

# Тільки integration тести
pytest tests/test_routes.py

# Специфічний тестовий клас
pytest tests/test_routes.py::TestAuthenticationEndpoints
```

## Структура Проекту

```
.
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI додаток та маршрути
│   ├── models.py         # SQLAlchemy моделі
│   ├── schemas.py        # Pydantic схеми
│   ├── security.py       # Аутентифікація та безпека
│   ├── database.py       # Настройка БД та Redis
│   └── config.py         # Конфігурація додатку
├── tests/
│   ├── __init__.py
│   ├── conftest.py       # Pytest конфігурація та фікстури
│   ├── test_models.py    # Unit тести для моделей
│   └── test_routes.py    # Integration тести для API
├── docs/
│   ├── conf.py           # Sphinx конфігурація
│   ├── index.rst         # Sphinx головна сторінка
│   ├── modules.rst       # Sphinx модулі
│   └── Makefile          # Для побудови документації
├── requirements.txt      # Залежності Python
├── pytest.ini           # Pytest конфігурація
├── docker-compose.yml   # Docker Compose конфіг
└── README.md           # Цей файл
```

## Особливості

### Redis Кешування

Поточний користувач кешується в Redis на 1 годину після аутентифікації, що зменшує кількість запитів до БД.

### Обмеження Кількості Запитів

Endpoint `/me` обмежений до 5 запитів на 60 секунд для запобігання зловживанню.

### Ролі Користувачів

- **user** (за замовчуванням): Звичайний користувач, може керувати своїми контактами
- **admin**: Адміністратор, може оновлювати свій аватар

### Безпека Паролів

- Паролі хешуються використовуючи bcrypt
- JWT токени підписуються з використанням HS256
- Токени скидання пароля дійсні 24 години

## Розробка

### Запуск у режимі розробки

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Форматування коду

```bash
black app/ tests/
```

### Лінтування

```bash
flake8 app/ tests/
```

## Середовище Розробки

Рекомендується встановити додаткові пакети для розробки:

```bash
pip install black flake8 mypy
```

## Ліцензія

MIT License

## Контакт

По питанням та пропозиціям: contact@example.com

`GET /contacts/?first_name=Іван&email=example@example.com`
