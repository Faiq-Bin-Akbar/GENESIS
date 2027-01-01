import sys
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import postgresql
from app import create_app
from app.models import db
from app.seed import seed

def schema_sql():
    d, out = postgresql.dialect(), []
    for t in db.metadata.sorted_tables:
        out.append(str(CreateTable(t).compile(dialect=d)).strip() + ";")
        out += [str(CreateIndex(i).compile(dialect=d)) + ";" for i in sorted(t.indexes, key=lambda i: i.name)]
    return "-- Optional: CREATE EXTENSION IF NOT EXISTS postgis;\nBEGIN;\n" + "\n\n".join(out) + "\nCOMMIT;\n"

app = create_app()
if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "schema": open("schema_postgresql.sql", "w").write(schema_sql())
    elif command in ("init", "seed"):
        with app.app_context(): db.create_all() if command == "init" else seed()
    else: app.run(debug=False)
