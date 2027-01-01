# GENESIS
University demonstration only, not a real emergency service.

## Run (Windows PowerShell)
Install Python 3.10+ and PostgreSQL (postgresql.org installer), then in the GENESIS folder:
```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
& "C:\Program Files\PostgreSQL\<version>\bin\createdb.exe" -U postgres genesis
Copy-Item .env.example .env
notepad .env   # set your password and SECRET_KEY
.\.venv\Scripts\python run.py init
.\.venv\Scripts\python run.py seed
.\.venv\Scripts\python run.py
```
Open http://127.0.0.1:5000. Internet is needed for maps, charts and Bootstrap.

## Demo logins (password `Demo@12345`)
`admin` (everything), `coordinator` (reports, assignments, inventory), `operator` (reports; read-only elsewhere).

## Test each module
Automated (uses in-memory SQLite): `.\.venv\Scripts\python -m pytest`

By hand: add a report, open it to see the AI explanation, approve a team, complete it under Assignments, edit a resource, and check the audit history and dashboard map.

## Backup and recovery
`pg_dump -U postgres -Fc genesis -f genesis.backup` and `pg_restore -U postgres -d genesis --clean genesis.backup`
