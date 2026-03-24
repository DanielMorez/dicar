# ДИКАР — Production-Ready Landing

Лэндинг для сбора заявок на подбор автомобиля. Заявки отправляются в Telegram-группу через бота.

## Стек

| Компонент | Роль |
|-----------|------|
| **FastAPI** | Web-приложение, API `/api/submit` |
| **Jinja2** | Серверный рендеринг HTML из шаблона |
| **Redis** | Throttling (3 заявки/сутки с IP) |
| **Nginx** | Reverse proxy, TLS termination |
| **Certbot** | Автоматическое получение и обновление Let's Encrypt сертификата |

## Структура проекта

```
dicar/
├── app/
│   ├── main.py              # FastAPI приложение
│   ├── config.py            # Настройки (Pydantic Settings + загрузка YAML)
│   ├── content.yaml         # ← Управляемый контент лэндинга
│   ├── routers/submit.py    # POST /api/submit
│   ├── services/
│   │   ├── telegram.py      # Отправка уведомлений в TG
│   │   └── throttle.py      # Redis rate-limiting
│   └── templates/index.html # Jinja2-шаблон
├── nginx/
│   ├── nginx.conf
│   └── conf.d/dicar.conf    # TLS + proxy
├── docker-compose.yml       # Продакшн
├── docker-compose.dev.yml   # Разработка (без TLS)
├── Dockerfile
└── .env.example
```

## Управление контентом

Весь текстовый контент лэндинга находится в `app/content.yaml`:

- Заголовки и подзаголовки (hero, секции)
- Статистика
- Направления (страны)
- Шаги процесса
- Преимущества
- Каталог автомобилей
- Отзывы
- Контакты
- Футер

После изменения файла достаточно перезапустить контейнер приложения:

```bash
docker compose restart app
```

## Деплой на сервер (production)

### 1. Подготовка

```bash
# Клонируем репозиторий
git clone <repo-url> /opt/dicar
cd /opt/dicar

# Создаём .env из примера
cp .env.example .env
# Заполняем .env: TG_BOT_TOKEN, TG_CHAT_ID, DOMAIN, CERTBOT_EMAIL
nano .env
```

### 2. Первое получение TLS-сертификата

Nginx не запустится без сертификатов, поэтому сначала получаем их через временный HTTP-конфиг:

```bash
# Активируем init-конфиг (только HTTP)
cp nginx/conf.d/dicar-init.conf.disabled nginx/conf.d/dicar-init.conf
# Временно отключаем HTTPS-конфиг
mv nginx/conf.d/dicar.conf nginx/conf.d/dicar.conf.disabled

# Запускаем только app + redis + nginx
docker compose up -d app redis nginx

# Получаем сертификат (заменить YOUR_DOMAIN и YOUR_EMAIL)
docker compose run --rm certbot certonly \
  --webroot -w /var/www/certbot \
  --email "${CERTBOT_EMAIL}" \
  --agree-tos --no-eff-email \
  -d "${DOMAIN}"

# Возвращаем HTTPS-конфиг
mv nginx/conf.d/dicar.conf.disabled nginx/conf.d/dicar.conf
rm nginx/conf.d/dicar-init.conf

# Перезапускаем nginx
docker compose restart nginx
```

### 3. Запуск всего стека

```bash
docker compose up -d
docker compose ps        # проверить статус
docker compose logs -f   # смотреть логи
```

### 4. Автообновление сертификата

Certbot-контейнер уже запущен и проверяет обновление каждые 12 часов. После обновления сертификата необходимо перезагрузить Nginx:

```bash
# Добавить в crontab на сервере:
# 0 3 * * 1 cd /opt/dicar && docker compose exec nginx nginx -s reload
```

## Разработка

```bash
cp .env.example .env
# Минимально нужны TG_BOT_TOKEN и TG_CHAT_ID (можно оставить пустыми для тестов)

docker compose -f docker-compose.dev.yml up --build
# Открыть: http://localhost:8000
```

Файл `app/content.yaml` смонтирован как volume — изменения подхватываются при перезапуске контейнера без пересборки образа.

## API

### `GET /`
Возвращает HTML лэндинга.

### `POST /api/submit`

Принимает `multipart/form-data`:

| Поле | Обязательное | Описание |
|------|--------------|----------|
| `name` | да | Имя клиента |
| `phone` | да | Телефон |
| `country` | нет | Страна поставки |
| `model` | нет | Марка и модель |
| `budget` | нет | Бюджет |
| `comment` | нет | Дополнительные пожелания |

**Ответы:**
- `200 OK` — `{"ok": true, "message": "..."}`
- `429 Too Many Requests` — превышен лимит (3 заявки в сутки с IP)
- `422 Unprocessable Entity` — ошибка валидации

### `GET /healthz`
Health-check: `{"status": "ok"}`
