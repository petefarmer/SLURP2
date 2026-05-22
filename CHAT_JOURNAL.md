# SLURP2 project chat journal

**Session date:** 2026-05-22  
**Repository:** [petefarmer/SLURP2](https://github.com/petefarmer/SLURP2) (local path often `SLURP-ERP`)  
**Cursor transcript:** `4e67df13-542f-4851-9b6e-a8268e34b329` (agent-transcripts)

Search keywords: `AWS`, `EC2`, `Remote-SSH`, `SLURP2`, `gunicorn`, `nginx`, `18080`, `migrate`, `CSRF`, `collectstatic`, `venv`, `pycairo`, `broken pipe`, `security group`, `xmllab`, `wildwoodingredients`, `commands.json`.

---

## Summary

Work in this session focused on running **SLURP2** on AWS for testing alongside existing production (**SLURP-ERP** / xmllab.ch / wildwoodingredients.com) without disturbing those services. Outcomes: Remote-SSH and SSH config, dedicated SLURP2 venv, **gunicorn-slurp2-test** + nginx on **port 18080**, migration fixes for fresh SQLite DBs, CSRF/static fixes, security group rule, admin user on test DB, operator command registry, and troubleshooting SSH “broken pipe” on Mac/Cursor.

---

## AWS host

| Item | Value |
|------|--------|
| Instance | `i-0045226d4cb5df158` |
| Public IP | `3.126.203.188` |
| DNS | `ec2-3-126-203-188.eu-central-1.compute.amazonaws.com` |
| SSH user | `ubuntu` |
| Key | `~/.ssh/qb-trace-keys.pem` |
| Security group | `launch-wizard-3` (`sg-0d2772bb4943a689a`) |

### Paths on server

| Purpose | Path |
|---------|------|
| SLURP2 code (test) | `/home/ubuntu/src/SLURP2` |
| SLURP2 venv | `/home/ubuntu/src/SLURP2/backend_django/venv` |
| Production app (gunicorn-slurp-erp) | `/home/ubuntu/src/SLURP-ERP/backend_django` |
| Production venv | `/home/ubuntu/src/SLURP-ERP/backend_django/venv` |
| Test gunicorn socket | `/home/ubuntu/src/SLURP2/run/gunicorn-slurp2-test.sock` |

### URLs

| Service | URL |
|---------|-----|
| SLURP2 test (HTTP only) | http://3.126.203.188:18080/ |
| Production xmllab | https://xmllab.ch/ (unchanged) |

---

## Remote-SSH and local SSH

- Project SSH config: `config/remote-ssh/slurp2-aws.conf` (gitignored; template: `slurp2-aws.conf.example`).
- Host alias: **`slurp2-aws`**.
- Cursor: set `remote.SSH.configFile` to absolute path of `slurp2-aws.conf`.
- Also added `Host slurp2-aws` to `~/.ssh/config` on Mac (same host as `slurp-aws`).
- **Broken pipe:** often client-side (Cursor terminal, Mac Wi‑Fi). Use `-F config/remote-ssh/slurp2-aws.conf`, `IPQoS none`, `ServerAliveInterval 30`. Avoid bare `ssh -i qb-trace-keys.pem` from `~` without keepalives.
- Disk on instance was ~92% full; freed space via `journalctl --vacuum`, `pip cache purge`.

---

## SLURP2 test stack (port 18080)

Does **not** modify xmllab.ch or wildwoodingredients.com nginx.

| File on server | Role |
|----------------|------|
| `/etc/systemd/system/gunicorn-slurp2-test.service` | Gunicorn → SLURP2 unix socket |
| `/etc/nginx/sites-enabled/slurp2-test` | Listens **18080**, proxies to socket |

Templates in repo: `config/remote-ssh/gunicorn-slurp2-test.service`, `config/remote-ssh/slurp2-test.nginx`.

Environment on gunicorn unit:

- `SITE_URL=http://3.126.203.188:18080`
- `CSRF_TRUSTED_ORIGINS=http://3.126.203.188:18080,http://127.0.0.1:18080,http://localhost:18080`

**Security group:** inbound TCP **18080** added to `sg-0d2772bb4943a689a` (was missing; caused external timeout while localhost worked).

---

## Python / Django on SLURP2 test

### venv (dedicated)

```bash
cd ~/src/SLURP2/backend_django
python3 -m venv venv
source venv/bin/activate
sudo apt install -y pkg-config libcairo2-dev cmake build-essential   # once, for pycairo
pip install -r requirements.txt
pip install gunicorn
```

### Migrations

- Fresh DB failed at **0054** (`no such table: erp_core_invoiceitem`) because migration **0019** deleted tables and **0019_recreate_invoice_state** only fixed Django state.
- **Fix:** `0054_invoiceitem_sales_order_item_and_total.py` made idempotent (SQLite create/rename columns); use `%s` not `?` in raw SQL for Django debug.
- Helper: `python manage.py repair_invoice_tables` before migrate when needed.
- **0111:** ProductionLog index rename (`makemigrations`).

### Static files (missing CSS)

```bash
python manage.py collectstatic --noinput
```

Nginx serves `/static/` from `backend_django/staticfiles/`.

### CSRF

`CSRF_TRUSTED_ORIGINS` in `wwi_erp/settings.py` + env on gunicorn unit for `http://<ip>:18080`.

### Test admin user

- Username: **`slurp2admin`** (superuser + ERP profile role **admin**).
- Password: set on server during session; **rotate** with `python manage.py changepassword slurp2admin` (not stored in repo).

---

## Production vs test

| | Production | SLURP2 test |
|---|------------|-------------|
| systemd | `gunicorn-slurp-erp` | `gunicorn-slurp2-test` |
| Code path | `~/src/SLURP-ERP` | `~/src/SLURP2` |
| Public access | xmllab.ch :443/80 | :18080 HTTP |
| Database | production `wwi_erp.db` | separate test `wwi_erp.db` |

Sync code SLURP2 → SLURP-ERP when promoting (see `config/remote-ssh/README.md`).

---

## Git commits (main)

| Commit | Topic |
|--------|--------|
| `bc86f73` | Fix 0054 migration, 0111 index, remote-ssh deploy docs/templates |
| `48060b8` | CSRF trusted origins for :18080 test |

---

## Command registry

Structured commands: **`commands.json`** (fields: `id`, `command`, `description`, `long_description`).  
Human-readable: **`COMMANDS.md`**.

### Connect (primary)

```bash
cd /path/to/SLURP2   # or SLURP-ERP clone
ssh -F config/remote-ssh/slurp2-aws.conf -o ServerAliveInterval=30 -o IPQoS=none slurp2-aws
```

### SLURP2 test service

```bash
sudo systemctl start gunicorn-slurp2-test
sudo systemctl restart gunicorn-slurp2-test
sudo systemctl status gunicorn-slurp2-test
```

### Deploy-ish on server (SLURP2)

```bash
cd ~/src/SLURP2/backend_django && source venv/bin/activate
git pull origin main
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart gunicorn-slurp2-test
```

---

## Issues encountered and fixes

| Symptom | Cause | Fix |
|---------|--------|-----|
| `Could not resolve hostname slurp2-aws` | Host not in default SSH config | `slurp2-aws.conf` + `~/.ssh/config` or Cursor `remote.SSH.configFile` |
| `externally-managed-environment` | pip on system Python | Use project `venv` |
| `pycairo` / cairo pkg-config | Missing OS libs | `apt install pkg-config libcairo2-dev cmake build-essential` |
| No space on device | ~7GB root volume full | cache/journal cleanup; remove old clones |
| `no such table: erp_core_invoiceitem` | Migration 0019 gap | Fixed 0054 + `repair_invoice_tables` |
| CSRF origin failed | :18080 not in trusted origins | `CSRF_TRUSTED_ORIGINS` + gunicorn env |
| Plain HTML, no CSS | No `staticfiles/` | `collectstatic` |
| Browser timeout on :18080 | SG had no 18080 | Added rule to `sg-0d2772bb4943a689a` |
| Used `https://` on 18080 | No TLS on test port | Use **http://** |
| `Broken pipe` after SSH login | Client/network/Cursor | `IPQoS none`, keepalives, use `-F` config, interactive terminal in Cursor |

---

## Related docs in repo

- `config/remote-ssh/README.md` — full AWS / nginx / gunicorn / pip / disk notes
- `AGENTS.md` — agent conventions
- `backend_django/AUTH_SETUP.md` — users and roles
- `backend_django/PYTHON_RUNTIME.md` — Python 3.12 / venv

---

## How to search this journal

- Ripgrep: `rg "18080|slurp2-aws|CSRF|0054" CHAT_JOURNAL.md`
- Cursor: open `CHAT_JOURNAL.md` or search workspace for keywords in the table at the top.

*Generated from Cursor agent session 2026-05-22. Update this file after major infra or deploy changes.*
