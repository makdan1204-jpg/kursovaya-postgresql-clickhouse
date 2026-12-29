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

Время загрузки ClickHouse включает разбор CSV клиентом. PostgreSQL COPY и подготовка индексов измерены отдельно. Мутации измерены по одному разу, а OPTIMIZE выполняется после аналитических запросов. Опубликованные медианы в `data/` относятся к другому эксперименту, запросы Q1–Q6 в нём отличаются от локальных.
