"""Creates the database user and database named in DATABASE_URL, if they do not exist."""

import os

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
with psycopg.connect(
    host=url.host, port=url.port, user="postgres", password=os.environ["POSTGRES_ADMIN_PASSWORD"], dbname="postgres",
    autocommit=True,
) as db:  # fmt: skip
    user, name = sql.Identifier(url.username), sql.Identifier(url.database)
    exists = db.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [url.username]).fetchone()
    verb = sql.SQL("ALTER" if exists else "CREATE")
    db.execute(sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(verb, user, sql.Literal(url.password)))
    if not db.execute("SELECT 1 FROM pg_database WHERE datname = %s", [url.database]).fetchone():
        db.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(name, user))
        db.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(name))
        print(f"> Created the database {url.database}")
