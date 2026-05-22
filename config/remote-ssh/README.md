# Remote-SSH to SLURP2 on AWS

Use this with the **Remote - SSH** extension in Cursor or VS Code to edit the SLURP2 codebase on your EC2 (or other Linux) host.

Production stack (from project docs): **nginx** → **Gunicorn** (`gunicorn-slurp-erp`), SQLite `wwi_erp.db` on the server.

## 1. Create your local config (not committed)

```bash
cd /path/to/SLURP2
cp config/remote-ssh/slurp2-aws.conf.example config/remote-ssh/slurp2-aws.conf
chmod 600 config/remote-ssh/slurp2-aws.conf
```

Edit `slurp2-aws.conf`:

| Setting | What to put |
|--------|-------------|
| `HostName` | EC2 public DNS or IP (e.g. `ec2-12-34-56-78.compute-1.amazonaws.com`) |
| `User` | `ubuntu` (Amazon Linux: often `ec2-user`) |
| `IdentityFile` | Path to your `.pem` key (e.g. `~/.ssh/slurp2-prod.pem`) |
| Open Folder path | e.g. `/home/ubuntu/src/SLURP2` on the current AWS host |

`slurp2-aws.conf` is listed in `.gitignore` so keys and hostnames stay off GitHub.

## 2. Point Remote-SSH at this file

**Cursor / VS Code** → Settings (`settings.json`), add:

```json
{
  "remote.SSH.configFile": "/Users/p/src/SLURP-ERP/config/remote-ssh/slurp2-aws.conf",
  "remote.SSH.remotePlatform": {
    "slurp2-aws": "linux"
  },
  "remote.SSH.showLoginTerminal": true
}
```

Use your machine’s absolute path to `slurp2-aws.conf`.

Alternative: add a `Host slurp2-aws` block to `~/.ssh/config` (same `HostName` / `IdentityFile` as `slurp-aws` if it is the same instance), or:

```sshconfig
Include /Users/p/src/SLURP-ERP/config/remote-ssh/slurp2-aws.conf
```

at the top of `~/.ssh/config`, then omit `remote.SSH.configFile`.

## 3. Connect

1. **Command Palette** → `Remote-SSH: Connect to Host…`
2. Choose **`slurp2-aws`**
3. **File → Open Folder** → `/home/ubuntu/src/SLURP2`
4. Trust the workspace when prompted

## 4. Optional tunnel host

Host **`slurp2-aws-tunnel`** forwards local `8080` → remote port `80` (adjust in the config if nginx listens elsewhere). Connect with:

`Remote-SSH: Connect to Host…` → `slurp2-aws-tunnel`, then browse `http://127.0.0.1:8080/`.

## 5. After code changes on the server

Typical deploy (paths vary by install):

```bash
cd /home/ubuntu/src/SLURP-ERP/backend_django   # gunicorn uses this path + venv/
source venv/bin/activate
pip install -r requirements.txt                # not system pip (see below)
python manage.py repair_erp_schema   # if DB/schema drift
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart gunicorn-slurp-erp
```

**`pip install -r requirements.txt` on Ubuntu 24.04** — if you see `externally-managed-environment`, do **not** use `/usr/bin/pip` on the system Python. Create or use the project venv first:

```bash
cd /home/ubuntu/src/SLURP-ERP/backend_django
python3 -m venv venv          # skip if venv/ already exists
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Use `-r` (hyphen), not `0r`. After editing `SLURP2` only, either install into that clone’s own `venv/` or deploy from `SLURP-ERP` where gunicorn points today.

**Cairo build deps (once per server):**

```bash
sudo apt install -y pkg-config libcairo2-dev cmake build-essential
```

**Working in `~/src/SLURP2` but serving from `SLURP-ERP`:** Gunicorn’s `WorkingDirectory` is `/home/ubuntu/src/SLURP-ERP/backend_django`. After changes in SLURP2, copy or pull into SLURP-ERP, then migrate and restart:

```bash
# example: rsync app code (keeps venv + DB on SLURP-ERP)
rsync -a --exclude venv --exclude '*.db' --exclude __pycache__ \
  ~/src/SLURP2/backend_django/ ~/src/SLURP-ERP/backend_django/

cd ~/src/SLURP-ERP/backend_django
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart gunicorn-slurp-erp
sudo systemctl reload nginx
```

**Disk (~7G root):** If pip fails with “No space left on device”, run `pip cache purge`, `sudo apt clean`, `sudo journalctl --vacuum-size=80M`, and remove unneeded trees (e.g. `~/src/SLURP-ERP-bak`).

## 6. SLURP2 test instance (port 18080)

Templates in this folder: `gunicorn-slurp2-test.service`, `slurp2-test.nginx`.

| File on server | Purpose |
|----------------|---------|
| `/etc/systemd/system/gunicorn-slurp2-test.service` | Gunicorn → `~/src/SLURP2/run/gunicorn-slurp2-test.sock` |
| `/etc/nginx/sites-enabled/slurp2-test` | Public test URL on port **18080** |

```bash
cd ~/src/SLURP2/backend_django && source venv/bin/activate
python manage.py collectstatic --noinput   # required once and after static/CSS changes
sudo systemctl restart gunicorn-slurp2-test
sudo systemctl reload nginx
curl -I http://127.0.0.1:18080/static/erp_core/css/slurp.css
```

Set `CSRF_TRUSTED_ORIGINS` and `SITE_URL` on the gunicorn unit (see `gunicorn-slurp2-test.service`) so login/forms work when browsing by public IP:port. After changing `settings.py`, pull on the server and restart gunicorn.

Browse **`http://`**`<ec2-public-ip>:18080/` (plain HTTP — there is no TLS on 18080). Open **TCP 18080** on the instance’s security group (`launch-wizard-3` / `sg-0d2772bb4943a689a` for the current host), or tunnel: `ssh -L 18080:127.0.0.1:18080 slurp2-aws`.

Production (**xmllab.ch**, **wildwoodingredients.com**, **gunicorn-slurp-erp**) is unchanged.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Could not resolve hostname slurp2-aws` | Cursor runs `ssh slurp2-aws` without your project `-F` file unless `remote.SSH.configFile` is set **or** `slurp2-aws` exists in `~/.ssh/config` |
| `pycairo` / `Dependency lookup for cairo` failed | Install OS libs, then retry pip: `sudo apt install -y pkg-config libcairo2-dev cmake build-essential` |
| `[Errno 28] No space left on device` during pip | Root volume is small (~7G). `pip cache purge`, `sudo apt clean`, remove old clones (e.g. `SLURP-ERP-bak`), then `pip install -r requirements.txt` again |
| Permission denied (publickey) | `chmod 600` on `.pem`; check `User` and `IdentityFile` |
| Host key changed | Remove old line from `~/.ssh/known_hosts` for that IP |
| Wrong folder | Confirm deploy path with `ls ~` / `find / -name wwi_erp.db 2>/dev/null` on the server |
| HTTP 400 on `git push` (local Mac only) | `git config http.version HTTP/1.1` — unrelated to SSH |

Repository: [github.com/petefarmer/SLURP2](https://github.com/petefarmer/SLURP2)
