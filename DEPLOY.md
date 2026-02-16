# Деплой iPhone Monitor

## Требования

На сервере нужен только Docker:

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com | sh
```

## Запуск

```bash
# 1. Клонируем проект
git clone YOUR_REPO_URL tg && cd tg

# 2. Создаём .env с токенами
cp .env.example .env
nano .env   # заполнить TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID

# 3. Запускаем
docker compose up -d --build
```

Всё. Бот работает, перезапускается автоматически при падении и после перезагрузки сервера.

## Управление

```bash
# Логи (live)
docker compose logs -f

# Или из файла
tail -f data/iphone_monitor.log

# Перезапуск
docker compose restart

# Остановка
docker compose down
```

## Обновление

```bash
git pull
docker compose up -d --build
```

## Данные

БД и логи хранятся в `./data/` на хосте (volume), не теряются при пересборке контейнера.
