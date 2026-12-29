FROM python:3.12-slim
WORKDIR /bench
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY benchmark.py generate.py import_csv.py search_catalog.py ./
COPY sql sql
CMD ["sleep", "infinity"]
