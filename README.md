# Калькулятор с применением кодирования Чёрча

Курсовой проект: арифметический калькулятор, в котором все операции выполняются через **кодирование Чёрча** (Church encoding).

## Возможности

- **Ядро**: Church-числительные, successor, сложение, умножение, степень, predecessor, вычитание
- **Десктоп**: PyQt6, светлая/тёмная тема, история, теория
- **Веб**: Flask + HTML/CSS/JS, та же история
- **БД**: одна PostgreSQL в Docker — и десктоп, и веб пишут/читают одну таблицу `history`
- **Тесты**: pytest (ядро + калькулятор; БД в тестах — временный SQLite)

## Структура

```
church_calculator/
├── core/           # Church + калькулятор
├── desktop/        # PyQt6
├── web/            # Flask
├── db/             # PostgreSQL (Docker)
├── tests/
├── docker-compose.yml
└── requirements.txt
```

## Быстрый старт

```bash
cd church_calculator
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. Поднять общую БД
docker compose up -d

# 2. Дождаться готовности Postgres (несколько секунд)
docker compose ps

# 3. Запуск приложений (оба используют одну БД)
python desktop/main.py             # десктоп
python web/app.py                  # веб → http://127.0.0.1:5000
```

Строка подключения по умолчанию (менять не обязательно):

```
postgresql://church:church_secret@localhost:5432/church_calculator
```

Переопределение:

```bash
export DATABASE_URL=postgresql://church:church_secret@localhost:5432/church_calculator
```

## Что в БД

Таблица `history`: выражение, операнды, оператор, результат, Church-представление, время (мс), источник (`desktop`/`web`), дата.

Десктоп и веб видят **одну** историю.

## Тесты

```bash
pytest tests/ -v
```

Тесты БД используют временный SQLite, чтобы не зависеть от Docker.

## Теория (кратко)

\[
n \equiv \lambda f.\, \lambda x.\, f^n(x)
\]

| Операция | λ-терм |
|----------|--------|
| Successor | λn. λf. λx. f (n f x) |
| Сложение | λm. λn. λf. λx. m f (n f x) |
| Умножение | λm. λn. λf. m (n f) |
| Степень | λb. λe. e b |

## Ограничения

- Только неотрицательные целые
- Большие степени медленные (особенность Church-кодирования)
- Деление в чистом виде не реализовано
