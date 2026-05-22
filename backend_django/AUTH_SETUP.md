# SLURP authentication setup

## First-time: create a user

1. Create a Django user (e.g. superuser):
   ```bash
   cd backend_django
   python manage.py createsuperuser
   ```
   Enter username, email, and password.

2. Assign an ERP role:
   - Open Django admin: http://127.0.0.1:8000/admin/
   - Log in with the same user.
   - Go to **ERP Core → User profiles**.
   - Add a **User profile** for your user and set **Role** to one of:
     - **Viewer** – read-only
     - **Operator** – can perform day-to-day operations
     - **Manager** – broader access
     - **Admin** – full access

3. Log in at http://127.0.0.1:8000/login/ with that username and password.

## Password reset

- Users click **Forgot password?** on the login page (`/password-reset/`).
- They enter their email; if it exists, they receive a reset link (uses `EMAIL_*` and `SITE_URL` in settings).
- The link opens `/reset/<uid>/<token>/` to set a new password.

## Roles (license tiers)

| Role     | Description |
|----------|-------------|
| Viewer   | Read-only access to data. |
| Operator | Can perform transactions (e.g. check-in, production, sales). |
| Manager  | Operator + higher-level actions (config, approvals). |
| Admin    | Full access; can manage users and roles in Django admin. |

Role checks are in place via `erp_core.permissions`; the API requires an authenticated user by default. You can restrict specific views or actions by role by adding permission classes to those viewsets.
