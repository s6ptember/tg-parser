# Техническое задание: Парсер iPhone объявлений TovGram

## 1. Общее описание проекта

### 1.1 Цель
Разработка автоматизированной системы мониторинга объявлений о продаже iPhone на площадке [TovGram](https://www.tovgram.com/tbilisi/category/iphone) с уведомлениями о выгодных предложениях через Telegram бота.

### 1.2 Основные функции
- Ежедневный парсинг 20 страниц для расчёта средних цен по моделям
- Мониторинг первой страницы каждые 20 минут
- Отправка уведомлений о выгодных предложениях (цена ≤ средняя - 10%)
- Хранение данных в SQLite базе

---

## 2. Структура целевого сайта

### 2.1 URL-схема

| Тип страницы | URL | Пример |
|--------------|-----|--------|
| Главная (список) | `https://www.tovgram.com/tbilisi/category/iphone` | Первая страница |
| Пагинация | `https://www.tovgram.com/tbilisi/category/iphone?page={N}` | `?page=2`, `?page=3` |
| Детальная | `https://www.tovgram.com/tbilisi/category/iphone/{slug}` | `/ad/iphone-14-pro-purple-128gb` |

### 2.2 Структура данных на странице списка

Каждое объявление содержит:
- **URL изображения**: `https://tovgram.fra1.digitaloceanspaces.com/ads/{uuid}.jpg`
- **Slug объявления**: извлекается из href (например: `iphone-14-pro-purple-128gb`)
- **Заголовок**: текст объявления (например: "iPhone 14 Pro purple 128gb")
- **Цена**: число + валюта "GEL" или "Цена не указана"
- **Время публикации**: относительное ("1 час назад") или дата ("30 янв. 2026 г.")

### 2.3 Структура детальной страницы

```
Поля для извлечения:
├── Заголовок: "iPhone 14 Pro purple 128gb"
├── Цена: "1 100 GEL"
├── Локация: "Тбилиси"
├── Категории: ["Смартфоны", "iPhone"]
├── Время публикации: "1 час назад" / дата
├── Контакт продавца: ссылка Telegram (https://t.me/username)
├── Источник: ссылка на телеграм группу (@baraholka_tbi)
├── Описание: полный текст объявления
├── Дата публикации: "01.02.26 09:36"
└── Изображения: массив URL
```

---

## 3. Поддерживаемые модели iPhone

### 3.1 Список моделей для отслеживания

```
iPhone 11, iPhone 11 Pro, iPhone 11 Pro Max
iPhone 12, iPhone 12 Mini, iPhone 12 Pro, iPhone 12 Pro Max
iPhone 13, iPhone 13 Mini, iPhone 13 Pro, iPhone 13 Pro Max
iPhone 14, iPhone 14 Plus, iPhone 14 Pro, iPhone 14 Pro Max
iPhone 15, iPhone 15 Plus, iPhone 15 Pro, iPhone 15 Pro Max
iPhone 16, iPhone 16 Plus, iPhone 16 Pro, iPhone 16 Pro Max
iPhone 17, iPhone 17 Pro, iPhone 17 Pro Max
```

### 3.2 Логика распознавания моделей

Приоритет парсинга (от более специфичного к общему):
1. `iPhone XX Pro Max` → модель "iPhone XX Pro Max"
2. `iPhone XX Pro` → модель "iPhone XX Pro"
3. `iPhone XX Plus` → модель "iPhone XX Plus"
4. `iPhone XX Mini` → модель "iPhone XX Mini"
5. `iPhone XX` → базовая модель "iPhone XX"

**Паттерны для поиска:**
```regex
# Основной паттерн (регистронезависимый)
(?:iphone|айфон)\s*(\d{2})\s*(pro\s*max|pro|plus|mini)?

# Альтернативные написания:
- "iphone 14 pro max"
- "iPhone14ProMax"
- "айфон 14 про макс"
- "Iphone 14 PM" (PM = Pro Max)
```

### 3.3 Нормализация названий

| Входные варианты | Нормализованное название |
|------------------|--------------------------|
| `iphone 14 pro max`, `iPhone14 Pro Max`, `айфон 14 про макс` | `iPhone 14 Pro Max` |
| `iphone 13 pm`, `13 pro max` | `iPhone 13 Pro Max` |
| `Айфон 11 про`, `iPhone 11 Pro` | `iPhone 11 Pro` |

---

## 4. Архитектура приложения

### 4.1 Структура проекта

```
iphone_monitor/
├── config/
│   ├── __init__.py
│   └── settings.py          # Конфигурация (env переменные)
├── database/
│   ├── __init__.py
│   ├── models.py             # SQLAlchemy модели
│   └── repository.py         # CRUD операции
├── parsers/
│   ├── __init__.py
│   ├── base.py               # Базовый класс парсера
│   ├── listing_parser.py     # Парсер страницы списка
│   └── detail_parser.py      # Парсер детальной страницы
├── services/
│   ├── __init__.py
│   ├── price_analyzer.py     # Расчёт средних цен
│   ├── model_detector.py     # Определение модели iPhone
│   └── telegram_notifier.py  # Отправка в Telegram
├── scheduler/
│   ├── __init__.py
│   └── jobs.py               # Планировщик задач
├── utils/
│   ├── __init__.py
│   ├── http_client.py        # HTTP клиент с retry/rate limiting
│   └── logger.py             # Логирование
├── main.py                   # Точка входа
├── requirements.txt
├── .env.example
└── README.md
```

### 4.2 Диаграмма компонентов

```
┌─────────────────────────────────────────────────────────────────┐
│                         SCHEDULER                                │
│  ┌──────────────────┐    ┌──────────────────────────────────┐   │
│  │ Daily Job        │    │ Monitor Job (every 20 min)       │   │
│  │ (00:00)          │    │                                  │   │
│  └────────┬─────────┘    └────────────────┬─────────────────┘   │
└───────────┼────────────────────────────────┼────────────────────┘
            │                                │
            ▼                                ▼
┌───────────────────────┐      ┌─────────────────────────────────┐
│   FULL PARSING        │      │      MONITORING                 │
│   (20 pages)          │      │      (page 1 only)              │
│                       │      │                                 │
│  ┌─────────────────┐  │      │  ┌─────────────────┐            │
│  │ ListingParser   │  │      │  │ ListingParser   │            │
│  └────────┬────────┘  │      │  └────────┬────────┘            │
│           │           │      │           │                     │
│           ▼           │      │           ▼                     │
│  ┌─────────────────┐  │      │  ┌─────────────────┐            │
│  │ ModelDetector   │  │      │  │ Check if new?   │────No──────┤
│  └────────┬────────┘  │      │  └────────┬────────┘            │
│           │           │      │           │ Yes                 │
│           ▼           │      │           ▼                     │
│  ┌─────────────────┐  │      │  ┌─────────────────┐            │
│  │ PriceAnalyzer   │  │      │  │ Price < avg-10%?│────No──────┤
│  │ (calc averages) │  │      │  └────────┬────────┘            │
│  └────────┬────────┘  │      │           │ Yes                 │
│           │           │      │           ▼                     │
│           ▼           │      │  ┌─────────────────┐            │
│  ┌─────────────────┐  │      │  │ DetailParser    │            │
│  │ Database        │  │      │  └────────┬────────┘            │
│  │ (save ads +     │  │      │           │                     │
│  │  avg prices)    │  │      │           ▼                     │
│  └─────────────────┘  │      │  ┌─────────────────┐            │
└───────────────────────┘      │  │ TelegramNotifier│            │
                               │  └────────┬────────┘            │
                               │           │                     │
                               │           ▼                     │
                               │  ┌─────────────────┐            │
                               │  │ Database        │            │
                               │  │ (save ad)       │            │
                               │  └─────────────────┘            │
                               └─────────────────────────────────┘
```

---

## 5. База данных

### 5.1 Схема SQLite

```sql
-- Таблица объявлений
CREATE TABLE ads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE NOT NULL,              -- Уникальный идентификатор объявления
    url TEXT NOT NULL,                       -- Полный URL объявления
    title TEXT NOT NULL,                     -- Заголовок
    price INTEGER,                           -- Цена в GEL (NULL если не указана)
    model TEXT,                              -- Нормализованное название модели
    storage TEXT,                            -- Объём памяти (64GB, 128GB, etc.)
    description TEXT,                        -- Описание (только для выгодных)
    seller_telegram TEXT,                    -- Telegram продавца
    source_group TEXT,                       -- Источник (телеграм группа)
    image_url TEXT,                          -- URL главного изображения
    published_at DATETIME,                   -- Дата публикации объявления
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_notified BOOLEAN DEFAULT FALSE        -- Было ли отправлено уведомление
);

-- Таблица средних цен
CREATE TABLE average_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT NOT NULL,                     -- Модель iPhone
    storage TEXT,                            -- Объём памяти (опционально)
    avg_price REAL NOT NULL,                 -- Средняя цена
    min_price INTEGER,                       -- Минимальная цена
    max_price INTEGER,                       -- Максимальная цена
    sample_count INTEGER NOT NULL,           -- Количество объявлений
    calculated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(model, storage)
);

-- Индексы
CREATE INDEX idx_ads_slug ON ads(slug);
CREATE INDEX idx_ads_model ON ads(model);
CREATE INDEX idx_ads_price ON ads(price);
CREATE INDEX idx_ads_created ON ads(created_at);
CREATE INDEX idx_avg_model ON average_prices(model);
```

---

## 6. Детальная спецификация компонентов

### 6.1 HTTP Client (`utils/http_client.py`)

```python
class HttpClient:
    """
    Асинхронный HTTP клиент с:
    - Rate limiting (max 1 запрос в секунду)
    - Retry логикой (3 попытки с exponential backoff)
    - Случайным User-Agent
    - Таймаутами
    """
    
    DEFAULT_TIMEOUT = 30
    MAX_RETRIES = 3
    RETRY_DELAY = [1, 2, 4]  # секунды
    REQUEST_DELAY = 1.0  # секунда между запросами
```

**User-Agent ротация:**
```python
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36...",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36...",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36...",
]
```

### 6.2 Listing Parser (`parsers/listing_parser.py`)

```python
class ListingParser:
    """
    Парсит страницу списка объявлений.
    
    Вход: номер страницы (1-20)
    Выход: List[AdPreview]
    
    AdPreview:
        slug: str           # "iphone-14-pro-purple-128gb"
        title: str          # "iPhone 14 Pro purple 128gb"
        price: int | None   # 1100 или None
        image_url: str      # URL изображения
        published_text: str # "1 час назад"
    """
```

**Селекторы для парсинга (BeautifulSoup):**
```python
# Карточка объявления
CARD_SELECTOR = 'a[href^="/tbilisi/ad/"]'

# Внутри карточки:
TITLE_SELECTOR = 'h3'  # или соответствующий элемент
PRICE_SELECTOR = '...'  # текст с "GEL"
IMAGE_SELECTOR = 'img'
```

### 6.3 Detail Parser (`parsers/detail_parser.py`)

```python
class DetailParser:
    """
    Парсит детальную страницу объявления.
    
    Вход: slug объявления
    Выход: AdDetail
    
    AdDetail:
        slug: str
        title: str
        price: int | None
        description: str
        seller_telegram: str | None  # https://t.me/username
        source_group: str | None     # @baraholka_tbi
        published_at: datetime
        images: List[str]
    """
```

### 6.4 Model Detector (`services/model_detector.py`)

```python
class ModelDetector:
    """
    Определяет модель iPhone из заголовка объявления.
    
    Методы:
    - detect(title: str) -> tuple[str | None, str | None]
      Возвращает (model, storage) или (None, None)
    
    Примеры:
    - "iPhone 14 Pro purple 128gb" → ("iPhone 14 Pro", "128GB")
    - "Айфон 11 про 256ГБ" → ("iPhone 11 Pro", "256GB")
    - "13 pro max 256 GB" → ("iPhone 13 Pro Max", "256GB")
    """
    
    SUPPORTED_MODELS = [
        "iPhone 11", "iPhone 11 Pro", "iPhone 11 Pro Max",
        "iPhone 12", "iPhone 12 Mini", "iPhone 12 Pro", "iPhone 12 Pro Max",
        "iPhone 13", "iPhone 13 Mini", "iPhone 13 Pro", "iPhone 13 Pro Max",
        "iPhone 14", "iPhone 14 Plus", "iPhone 14 Pro", "iPhone 14 Pro Max",
        "iPhone 15", "iPhone 15 Plus", "iPhone 15 Pro", "iPhone 15 Pro Max",
        "iPhone 16", "iPhone 16 Plus", "iPhone 16 Pro", "iPhone 16 Pro Max",
        "iPhone 17", "iPhone 17 Pro", "iPhone 17 Pro Max",
    ]
    
    STORAGE_VARIANTS = ["64GB", "128GB", "256GB", "512GB", "1TB"]
```

### 6.5 Price Analyzer (`services/price_analyzer.py`)

```python
class PriceAnalyzer:
    """
    Рассчитывает и хранит средние цены.
    
    Методы:
    - calculate_averages(ads: List[Ad]) -> Dict[str, AveragePrice]
      Группирует по моделям, вычисляет avg/min/max
    
    - is_good_deal(model: str, price: int, threshold: float = 0.10) -> bool
      Проверяет: price <= avg_price * (1 - threshold)
    
    - get_average(model: str) -> AveragePrice | None
      Получает текущую среднюю цену для модели
    """
```

**Логика расчёта:**
```python
def calculate_averages(ads: List[Ad]) -> Dict[str, AveragePrice]:
    # Группировка по модели
    by_model = defaultdict(list)
    for ad in ads:
        if ad.model and ad.price:
            by_model[ad.model].append(ad.price)
    
    # Расчёт статистики
    averages = {}
    for model, prices in by_model.items():
        if len(prices) >= 3:  # Минимум 3 объявления
            averages[model] = AveragePrice(
                model=model,
                avg_price=statistics.mean(prices),
                min_price=min(prices),
                max_price=max(prices),
                sample_count=len(prices)
            )
    return averages
```

### 6.6 Telegram Notifier (`services/telegram_notifier.py`)

```python
class TelegramNotifier:
    """
    Отправляет уведомления через Telegram Bot API.
    
    Требуемые env переменные:
    - TELEGRAM_BOT_TOKEN
    - TELEGRAM_CHAT_ID
    """
    
    async def send_deal_notification(self, ad: AdDetail, avg_price: float) -> bool:
        """
        Отправляет уведомление о выгодном предложении.
        """
```

**Формат сообщения:**
```
🔥 ВЫГОДНОЕ ПРЕДЛОЖЕНИЕ!

📱 iPhone 14 Pro 128GB
💰 Цена: 1,100 GEL
📊 Средняя цена: 1,350 GEL
💸 Выгода: 250 GEL (-18.5%)

📝 Описание:
Продам iPhone 14 Pro, purple, в идеальном состоянии.
• Носился всегда в чехле и с защитным стеклом.
• 128 gb
• 78% акк.

👤 Продавец: @lienka_pro
📍 Источник: @baraholka_tbi
📅 Опубликовано: 01.02.26 09:36

🔗 Ссылка: https://www.tovgram.com/tbilisi/ad/iphone-14-pro-purple-128gb
```

---

## 7. Расписание задач

### 7.1 Ежедневный полный парсинг

```
Время: 00:00 (полночь)
Действия:
1. Парсинг 20 страниц (~480 объявлений)
2. Определение моделей для каждого объявления
3. Расчёт средних цен по моделям
4. Сохранение объявлений в БД
5. Обновление таблицы average_prices
```

### 7.2 Мониторинг (каждые 20 минут)

```
Интервал: каждые 20 минут
Действия:
1. Парсинг первой страницы (~24 объявления)
2. Для каждого объявления:
   a. Проверка: есть ли slug в БД?
   b. Если нет → новое объявление
   c. Определение модели и цены
   d. Проверка: price <= avg_price * 0.9?
   e. Если да → парсинг детальной страницы
   f. Отправка уведомления в Telegram
   g. Сохранение в БД с is_notified=True
```

---

## 8. Конфигурация

### 8.1 Переменные окружения (.env)

```env
# Telegram
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHAT_ID=123456789

# Database
DATABASE_URL=sqlite:///./iphone_monitor.db

# Parsing
BASE_URL=https://www.tovgram.com
PAGES_TO_PARSE=20
MONITOR_INTERVAL_MINUTES=20
DAILY_PARSE_HOUR=0

# Thresholds
PRICE_THRESHOLD_PERCENT=10
MIN_SAMPLES_FOR_AVERAGE=3

# Rate limiting
REQUEST_DELAY_SECONDS=1.0
MAX_RETRIES=3

# Logging
LOG_LEVEL=INFO
LOG_FILE=iphone_monitor.log
```

---

## 9. Обработка ошибок

### 9.1 Стратегия retry

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((aiohttp.ClientError, asyncio.TimeoutError))
)
async def fetch_page(url: str) -> str:
    ...
```

### 9.2 Логирование

```python
# Уровни логирования:
DEBUG: Детали HTTP запросов, HTML парсинга
INFO: Успешные операции (парсинг страницы, найдено N объявлений)
WARNING: Пропущенные объявления (не удалось определить модель/цену)
ERROR: Ошибки сети, парсинга, БД
CRITICAL: Невозможно продолжить работу
```

### 9.3 Обработка edge cases

| Ситуация | Обработка |
|----------|-----------|
| Цена не указана | `price = None`, не участвует в расчёте средней |
| Модель не определена | Сохраняется с `model = None`, пропускается при мониторинге |
| Сайт недоступен | Retry 3 раза, логирование, пропуск итерации |
| Telegram недоступен | Retry 3 раза, сохранение с `is_notified = False` |
| Дубликат slug | Пропуск (уже в БД) |
| Изменение структуры HTML | Логирование ошибки парсинга, graceful degradation |

---

## 10. Требования к безопасности

### 10.1 Хранение секретов
- Все токены в `.env` файле
- `.env` добавлен в `.gitignore`
- Использование `python-dotenv` для загрузки

### 10.2 Rate limiting
- Минимум 1 секунда между запросами
- Случайный User-Agent
- Обработка HTTP 429 (Too Many Requests)

### 10.3 Валидация данных
- Проверка формата цены перед сохранением
- Санитизация URL и текстовых полей
- Защита от SQL injection (использование ORM)

---

## 11. Зависимости

### 11.1 requirements.txt

```
# HTTP
aiohttp>=3.9.0
aiohttp-retry>=2.8.0

# HTML Parsing
beautifulsoup4>=4.12.0
lxml>=5.0.0

# Database
sqlalchemy>=2.0.0
aiosqlite>=0.19.0

# Scheduling
apscheduler>=3.10.0

# Configuration
python-dotenv>=1.0.0
pydantic>=2.0.0
pydantic-settings>=2.0.0

# Telegram
aiogram>=3.0.0

# Utilities
tenacity>=8.2.0  # для retry декораторов

# Development
pytest>=7.4.0
pytest-asyncio>=0.21.0
black>=23.0.0
ruff>=0.1.0
```

---

## 12. Запуск и развёртывание

### 12.1 Локальный запуск

```bash
# Установка зависимостей
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Настройка
cp .env.example .env
# Отредактировать .env

# Запуск
python main.py
```

### 12.2 Docker (опционально)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

---

## 13. Метрики успеха

- Парсинг 20 страниц < 5 минут
- Мониторинг первой страницы < 30 секунд
- Уведомление отправляется < 1 минуты после появления объявления
- Точность определения модели > 95%
- Uptime системы > 99%
