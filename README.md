# Тема 10 — PostgreSQL и ClickHouse
Восстановленный стенд по отчёту. Требуется Docker Compose, Python 3.10+, достаточно диска и ОЗУ для двух контейнеров по 4 ГиБ.
```
docker compose up -d --wait
python -m pip install -r requirements.txt
python run_all.py
python analysis.py
```
Быстрая проверка: `python generate.py --rows 10000`, затем `python benchmark.py --out results/smoke`.
ВНИМАНИЕ: benchmark удаляет и пересоздаёт таблицу events в локальных учебных БД, затем изменяет и удаляет одну строку. Не использовать с рабочими БД.
Фактические замеры PostgreSQL и ClickHouse в Docker находятся в `results/`. В каждом завершённом прогоне есть `raw.csv`, `summary.csv`, `metadata.json` (загрузка, объём и сжатие) и `mutations.csv` (UPDATE/DELETE с проверкой состояния строки).

## Задание № 4. Импорт CSV

На свежей базе выполните `python import_csv.py data/import_valid.csv --protocol results/import-valid.json`, затем
`python import_csv.py data/import_invalid.csv --protocol results/import-invalid.json`.
Дополнительный флаг `--header` включает проверку заголовка.
Импорт загружает отдельную таблицу `csv_import.events`, сверяет значения со справочником и откатывает пакет при любой ошибке.
Некорректный файл возвращает код 2 и содержит причины отказа в JSON.

## Задания № 9 и № 13

Команда `docker compose up -d --build --wait` поднимает PostgreSQL, ClickHouse, контейнер утилит и сервис бэкапа PostgreSQL. Базы и копии используют отдельные постоянные тома. ClickHouse заново заполняется из воспроизводимого CSV. Порты можно задать переменными `BENCH_PG_PORT` и `BENCH_CH_PORT`.

Для полнотекстового поиска: `docker compose exec -T app python search_catalog.py товаров --init`. Скрипт создаёт справочник типов событий, сравнивает поиск с русской морфологией и ILIKE и печатает медианы повторов.

Время загрузки ClickHouse включает разбор CSV клиентом. PostgreSQL COPY и подготовка индексов измерены отдельно. Мутации измерены по одному разу, а OPTIMIZE выполняется после аналитических запросов. Опубликованные медианы в `data/` относятся к другому эксперименту, запросы Q1–Q6 в нём отличаются от локальных.
