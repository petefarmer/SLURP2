# SLURP Django application

SLURP is a **standard Django application**: session authentication, server-rendered templates, HTMX for partial page updates, and Django REST Framework under `/api/` for JSON endpoints used by PDF generation and internal actions.

There is **no separate React or Vite frontend**.

## Run locally

```bash
cd backend_django
source .venv/bin/activate   # Windows: see run-server.ps1 / PYTHON_RUNTIME.md
python manage.py runserver
```

Open **http://127.0.0.1:8000/** and log in (`createsuperuser` or an existing account).

Windows shortcut from repo root:

```powershell
.\scripts\start-slurp-dev.ps1
```

## URLs

| Area | Path |
|------|------|
| Dashboard | `/` |
| Login / logout | `/login/`, `/logout/` |
| Password reset | `/password-reset/` |
| Inventory | `/inventory/` — items, lots, **check-in**, POs, tables |
| Finance | `/finance/dashboard/` — overview, GL, invoicing, pricing, reports |
| Production | `/production/batches/` — repack create, close batch |
| Quality | `/quality/vendors/` — create, approve |
| Sales | `/sales/orders/` — create, edit, allocate; customers |
| Admin | `/admin/` |
| REST API | `/api/` (session auth; used by PDF links and server actions) |

### Write workflows (Django forms → DRF via `drf_bridge`)

| Workflow | Path |
|----------|------|
| Check in | `/inventory/check-in/` |
| Reverse check-in | `/inventory/reverse-check-in/` |
| Indirect checkout | `/inventory/indirect-checkout/` |
| Inventory table | `/inventory/table/` |
| Purchase orders | `/inventory/purchase-orders/`, create `/inventory/purchase-orders/create/` |
| Create item | `/inventory/items/create/` |
| Activity logs | `/inventory/activity-logs/` |
| Lot hold / release | `/inventory/lots/<id>/hold/`, `/inventory/lots/<id>/release/` |
| Create sales order | `/sales/orders/create/` |
| Edit / allocate SO | `/sales/orders/<id>/edit/`, `/sales/orders/<id>/allocate/` |
| Create customer | `/sales/customers/create/` |
| Repack batch | `/production/batches/create/repack/` |
| Create / approve vendor | `/quality/vendors/create/`, `/quality/vendors/<id>/approve/` |
| Finance dashboard / KPIs | `/finance/dashboard/`, `/finance/kpis/` |
| General ledger | `/finance/general-ledger/` |
| Journal entries | `/finance/journal-entries/` |
| Fiscal periods | `/finance/fiscal-periods/` |
| Bank reconciliation | `/finance/bank-reconciliation/` |
| Invoices / AR / AP | `/finance/invoices/`, `/finance/receivable/`, `/finance/payable/` |
| Pricing / cost master | `/finance/pricing/`, `/finance/cost-master/` |
| Reports / P&amp;L | `/finance/reports/`, `/finance/reports/pl-actual/`, `/finance/reports/pl-proforma/` |
| Record payment | `/finance/payments/record/` |
| Journal entry (create) | `/finance/journal-entries/create/` |

## Tests

```bash
cd backend_django
python manage.py test erp_core.tests.test_web_user_context \
  erp_core.tests.test_web_views \
  erp_core.tests.test_web_invoices \
  erp_core.tests.test_web_modules \
  erp_core.tests.test_web_inventory_lots \
  erp_core.tests.test_web_sales_actions \
  erp_core.tests.test_web_workflows \
  --settings=wwi_erp.settings_test
```

## Layout

| Path | Purpose |
|------|---------|
| `backend_django/erp_core/web/` | Web views, URL routing, list helpers |
| `backend_django/erp_core/templates/erp_core/` | Templates + HTMX partials |
| `backend_django/erp_core/static/erp_core/` | CSS |
| `backend_django/erp_core/views.py` | DRF ViewSets (`/api/`) |

## SQLite schema drift

If the app errors with `no such table` or `no such column` but `migrate` says there is nothing to apply, the DB file is behind Django’s migration history. From `backend_django/`:

```bash
python manage.py repair_erp_schema --dry-run   # list gaps
python manage.py repair_erp_schema             # fix tables/columns
python manage.py migrate
```

Migration `0110_repair_sqlite_schema` runs the same repair on deploy.

## Production static files

```bash
python manage.py collectstatic
```

Serve `/static/` and `/media/` from your reverse proxy (nginx) alongside Gunicorn.

## Environment

| Variable | Purpose |
|----------|---------|
| `SITE_URL` | Base URL in password-reset emails (default `http://127.0.0.1:8000`) |
