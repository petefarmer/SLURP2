# SLURP2 — Agent instructions

These instructions apply to all Agent (Chat) work in this repository ([petefarmer/SLURP2](https://github.com/petefarmer/SLURP2)).

## Django-first implementation

- SLURP is a **Django web application** (templates + HTMX). Do not add or restore a separate React/Vite SPA.
- Prefer **Django built-ins** over custom or third-party alternatives when they fit:
  - ORM and `QuerySet` APIs (avoid raw SQL unless necessary for migrations, drift repair, or documented performance needs)
  - `django.forms` / DRF serializers already used in the project
  - `django.contrib.auth`, permissions, and session/auth flows
  - `django.test.TestCase`, `TransactionTestCase`, and `django.test.Client` / DRF `APIClient` for tests
  - Management commands (`manage.py`) for one-off or operational tasks
  - Migrations for schema changes (defensive `RunPython` when SQLite drift is known)
- Do not introduce parallel frameworks (e.g. another ORM, ad-hoc routing, or bespoke auth) when Django already provides a supported path.
- Match existing patterns in `backend_django/erp_core/` before adding new abstractions.
- New screens belong in `erp_core/web/`, templates under `erp_core/templates/erp_core/`, and URLs in `erp_core/web/urls.py`. Reuse DRF ViewSet logic via `erp_core/web/drf_bridge.py` when business rules already live on `/api/`.

## Unit tests (required for Python functions)

- For **each new or materially changed Python function** (module-level helpers, service functions, model methods, view logic extracted for testing), add a **unit test** using **`unittest`** via **`django.test.TestCase`** (or `SimpleTestCase` when the DB is not needed).
- Place tests under `backend_django/erp_core/tests/` (create the package if missing), named `test_<module>.py`, mirroring the module under test.
- Tests must be **deterministic**: no reliance on production data, external APIs, or wall-clock timing unless explicitly mocked.
- Run the relevant tests before considering work complete, e.g.:

  ```bash
  cd backend_django
  source .venv/bin/activate   # or project venv on the server
  python manage.py test erp_core.tests.test_<module> --settings=wwi_erp.settings_test
  ```

## Definition of done

- **Keep working on the task until all added/updated unit tests pass** (and existing tests in touched areas still pass).
- If a test fails, fix the implementation or the test for a real bug—do not delete or skip tests to greenwash the run.
- Do not mark a task complete after a single failed test run without attempting a fix.

## No hallucinations

- **Do not invent** APIs, model fields, migration names, file paths, env vars, systemd units, or AWS/infra details. **Read the codebase or config** first.
- If something is unknown (e.g. server paths, credentials, whether a table exists), **inspect** (`grep`, `read` files, `manage.py shell`, `PRAGMA table_info`, etc.) or **ask**—do not guess.
- Do not claim tests passed, migrations applied, or commands ran without actually running them in the environment you are using.
- Prefer citing real paths and symbols from this repo over generic examples.

## Project context (quick reference)

- **Application:** `backend_django/` — Django, Python **3.12**, SQLite `wwi_erp.db` at repo root.
- **Web UI:** http://127.0.0.1:8000/ — `python manage.py runserver` from `backend_django/`.
- **API:** `/api/` — DRF; keep for PDFs, ship/issue/allocate actions invoked from web views, and optional integrations.
- **Production (AWS):** Gunicorn `gunicorn-slurp-erp`, nginx → Django; DB may have migration/state drift—run `python manage.py repair_erp_schema` then `migrate` (migration `0110_repair_sqlite_schema` runs the same repair automatically).
