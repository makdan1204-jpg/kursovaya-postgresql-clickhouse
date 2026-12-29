"""Validated, all-or-nothing CSV import into a separate PostgreSQL schema."""
import argparse
import csv
import json
import os
from datetime import date
from pathlib import Path

import psycopg

FIELDS = ("event_id", "event_day", "user_id", "event_type", "country", "device",
          "duration_ms", "revenue_cents", "payload")
DEFAULT_DSN = "host=127.0.0.1 port=55432 dbname=bench user=bench password=bench_local_only"
REFERENCE = {
    "event_type": ("view", "search", "cart", "purchase"),
    "country": ("RU", "US", "PL", "DE", "FR", "GB", "KZ", "TR"),
    "device": ("mobile", "desktop", "tablet"),
}


def parse(row, dictionaries):
    if len(row) != len(FIELDS):
        raise ValueError(f"ожидалось {len(FIELDS)} полей")
    record = (int(row[0]), date.fromisoformat(row[1]), int(row[2]), *row[3:6],
              int(row[6]), int(row[7]), row[8])
    if not 0 < record[0] <= 2**63 - 1 or not 0 < record[2] <= 2**31 - 1:
        raise ValueError("идентификатор вне диапазона")
    for field, value in zip(("event_type", "country", "device"), record[3:6]):
        if value not in dictionaries[field]:
            raise ValueError(f"{field}: нет значения в справочнике")
    if any(not 0 <= value <= 2**31 - 1 for value in record[6:8]):
        raise ValueError("длительность или сумма вне диапазона")
    if len(record[8]) > 80 or "\x00" in record[8]:
        raise ValueError("недопустимое поле payload")
    return record


def import_events(path, dsn, header=False):
    result = {"source": str(path), "read": 0, "inserted": 0, "rejected": [], "status": "rolled_back"}
    with psycopg.connect(dsn) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS csv_import")
        conn.execute("""CREATE TABLE IF NOT EXISTS csv_import.dictionary (
            field text NOT NULL, value text NOT NULL, PRIMARY KEY (field, value))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS csv_import.events (
            event_id bigint PRIMARY KEY, event_day date NOT NULL, user_id integer NOT NULL,
            event_type text NOT NULL, country char(2) NOT NULL, device text NOT NULL,
            duration_ms integer NOT NULL CHECK(duration_ms >= 0),
            revenue_cents integer NOT NULL CHECK(revenue_cents >= 0), payload varchar(80) NOT NULL)""")
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO csv_import.dictionary VALUES (%s,%s) ON CONFLICT DO NOTHING",
                            [(k, v) for k, values in REFERENCE.items() for v in values])
        values = {k: set() for k in REFERENCE}
        for field, value in conn.execute("SELECT field,value FROM csv_import.dictionary"):
            if field in values:
                values[field].add(value)
        conn.execute("LOCK TABLE csv_import.events IN SHARE ROW EXCLUSIVE MODE")
        existing = {row[0] for row in conn.execute("SELECT event_id FROM csv_import.events")}
        errors, records = result["rejected"], []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            try:
                if header and tuple(next(reader, ())) != FIELDS:
                    errors.append({"line": 1, "reason": "некорректный заголовок"})
                if not errors:
                    for row in reader:
                        result["read"] += 1
                        try:
                            record = parse(row, values)
                            if record[0] in existing:
                                raise ValueError("повтор event_id в файле или базе")
                            existing.add(record[0])
                            records.append(record)
                        except ValueError as exc:
                            errors.append({"line": reader.line_num, "reason": str(exc)})
            except (csv.Error, UnicodeError) as exc:
                errors.append({"line": reader.line_num + 1, "reason": str(exc)})
        if not result["read"] and not errors:
            errors.append({"line": 1, "reason": "нет записей"})
        if errors:
            conn.rollback()
            return result
        with conn.cursor().copy("COPY csv_import.events FROM STDIN") as copy:
            for record in records:
                copy.write_row(record)
        conn.commit()
        result.update(status="committed", inserted=len(records))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--header", action="store_true")
    parser.add_argument("--protocol", type=Path, required=True)
    args = parser.parse_args()
    result = import_events(args.input, os.getenv("PG_DSN", DEFAULT_DSN), args.header)
    args.protocol.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["status"] == "committed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
