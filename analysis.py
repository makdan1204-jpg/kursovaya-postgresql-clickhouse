import csv
from pathlib import Path
with Path('data/published_medians.csv').open() as f:
    for r in csv.DictReader(f):
        pg=r['postgresql_ms'];ch=float(r['clickhouse_ms']);print(r['dataset_rows'],r['query'],('>' if pg.startswith('>') else '')+str(round(float(pg.lstrip('>'))/ch,2)))
