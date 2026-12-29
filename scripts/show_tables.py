"""Shows every table and its row count, or the newest rows of one table."""

import os
import sys

import psycopg
from psycopg import sql

HIDDEN = {"password_hash"}

with psycopg.connect(os.environ["DATABASE_URL"].replace("+psycopg", "")) as db:
    tables = [r[0] for r in db.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY 1")]
    if len(sys.argv) > 1:
        if sys.argv[1] not in tables:
            sys.exit(f"Unknown table. Choose one of: {', '.join(tables)}")
        table = sql.Identifier(sys.argv[1])
        order = "created_at" if sys.argv[1] != "assessments" else "started_at"
        rows = db.execute(sql.SQL("SELECT * FROM {} ORDER BY {} DESC LIMIT 10").format(table, sql.Identifier(order)))
        names = [c.name for c in rows.description]
        for row in rows:
            print("-" * 60)
            for name, value in zip(names, row, strict=True):
                if name not in HIDDEN:
                    print(f"{name:>20}  {str(value)[:110]}")
    else:
        for name in tables:
            count = db.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(name))).fetchone()[0]
            print(f"{name:<20} {count:>6} rows")
