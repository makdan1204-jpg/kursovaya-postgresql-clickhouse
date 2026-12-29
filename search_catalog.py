"""Compare morphology-aware catalog search with literal substring search."""
import argparse
import json
import os
import statistics
import time
from pathlib import Path

import psycopg

from import_csv import DEFAULT_DSN

FTS = """SELECT code, ts_rank(document, plainto_tsquery('russian', %s)) AS rank
FROM event_catalog WHERE document @@ plainto_tsquery('russian', %s)
ORDER BY rank DESC, code"""
ILIKE = """SELECT code FROM event_catalog
WHERE description ILIKE %s ESCAPE '!' ORDER BY code"""


def measure(conn, sql, params, repeats=40):
    rows = conn.execute(sql, params).fetchall()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        conn.execute(sql, params).fetchall()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return {"codes": [row[0] for row in rows], "median_ms": statistics.median(samples),
            "stdev_ms": statistics.stdev(samples)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term")
    parser.add_argument("--init", action="store_true")
    arguments = parser.parse_args()
    with psycopg.connect(os.getenv("PG_DSN", DEFAULT_DSN)) as connection:
        if arguments.init:
            connection.execute(Path("sql/search.sql").read_text())
        term = arguments.term
        pattern = "%" + term.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
        print(json.dumps({"term": term, "repeats": 40,
                          "fts": measure(connection, FTS, (term, term)),
                          "ilike": measure(connection, ILIKE, (pattern,))},
                         ensure_ascii=False, indent=2))
