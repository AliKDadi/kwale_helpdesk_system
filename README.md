# Kwale County ICT Help Desk and Ticketing Management System

A Django implementation of the system described in the accompanying project
documentation (industrial attachment, ICT Department, County Government of
Kwale). It provides three role-based portals — **County Employee**,
**ICT Technician**, and **ICT Administrator** — for reporting, assigning,
tracking, and resolving internal ICT support tickets.

This matches the system analysis and design in Chapter Four of the project
report (three-tier architecture, the ERD in Section 4.13, and the functional
requirements in Section 4.6.1), and the technology stack in Chapter Five
(Section 5.2.1): Django, MySQL (SQLite by default here for easy setup), and
a Bootstrap-influenced custom frontend.

## Features

- Role-based access control (Employee / Technician / Administrator), backed
  by a `Profile` model extending Django's built-in `User`.
- **Employee self-registration**: anyone can create their own County
  Employee account from the login page ("Don't have an account?
  Register") — they choose their own password immediately, no
  administrator involvement needed. ICT Technicians and Administrators
  are still registered by an existing administrator (see below), so
  people can't grant themselves elevated access.
- **Forgot password**: a "Forgot password?" link on the login page sends
  a one-time reset link by email (see *Email / forgot-password setup*
  below), matching Django's standard, secure reset flow.
- **Admin-managed registration**: an administrator registers technicians,
  other administrators, or employees on someone's behalf from the
  *Members* page. The system generates a username automatically and
  assigns the default password `kwale2026`.
- **Forced password change**: anyone signed in with the default password
  (i.e. an admin-registered account that hasn't been changed yet) is
  automatically redirected to a Change Password page before they can use
  the rest of the system — they can't skip it. Self-registered accounts
  and accounts reset via the "forgot password" email skip this, since
  the member already set their own password.
- **Duplicate-email protection**: registering (self or admin-driven) or
  editing a profile with an email address already in use shows a clear
  validation error instead of silently creating a conflicting account.
- **Password confirmation matching**: every password form (registration,
  change-password, and reset-confirm) validates that the two password
  fields match and that the old password was correct where relevant,
  with clear inline error messages.
- **Show/hide password toggle**: an eye icon on every password field
  lets users reveal what they've typed.
- **Self-service profiles**: every member can update their own name,
  email, and upload a profile picture from *My Profile*.
- **Member management**: administrators can edit any member's role,
  department, and active status, or reset a member's password back to
  the default from the Members page.
- Employees submit tickets with a category, priority, description, and
  optional file attachment, and track their own tickets.
- Technicians see their assigned queue, update ticket status, and add
  resolution notes.
- Administrators assign tickets to technicians, and view a dashboard with
  open/resolved counts, average resolution time, tickets-by-category, and
  recent activity.
- Full audit log of key actions on every ticket.
- Django admin site for direct data management.

## Email / forgot-password setup

Password reset emails are printed to the console by default (Django's
`console` email backend) — this means the "forgot password" flow works
immediately for local development and testing with zero setup: when you
request a reset, the email (including the reset link) appears in the
terminal running `manage.py runserver`, and you can copy the link from
there.

To have real emails actually delivered to people's inboxes, follow the
steps below.

### Step 1 — Create a `.env` file

In the project root (the same folder as `manage.py`), copy the example
file:

```bash
# Mac/Linux
cp .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env
```

This file holds your real credentials and is already excluded from
version control via `.gitignore` — it will never be committed.

### Step 2 — Get a Gmail App Password (easiest option for testing/small deployments)

Gmail won't accept your normal account password for apps like this — you
need a dedicated **App Password**. It's free and takes about two minutes:

1. Go to **myaccount.google.com/security**.
2. Under "How you sign in to Google," turn on **2-Step Verification** if
   it isn't already on (required before Google will let you create an
   App Password).
3. Go to **myaccount.google.com/apppasswords** (or search "App Passwords"
   in your Google Account settings).
4. Under "App name," type something like `Kwale ICT Help Desk` and click
   **Create**.
5. Google shows you a **16-character password** (like `abcd efgh ijkl
   mnop`). Copy it — this is what goes in your `.env` file, *not* your
   normal Gmail password.

> Using the county's own email system instead of Gmail? Skip to
> **"Using a different email provider"** below — the steps are the same,
> just with different `EMAIL_HOST`/port values.

### Step 3 — Fill in your `.env` file

Open `.env` in VS Code and edit these lines:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-actual-address@gmail.com
EMAIL_HOST_PASSWORD=the16characterapppassword
DEFAULT_FROM_EMAIL=Kwale ICT Help Desk <your-actual-address@gmail.com>
```

- `EMAIL_HOST_PASSWORD` is the App Password from Step 2 — you can paste
  it with or without the spaces Google showed you, both work.
- Save the file.

### Step 4 — Restart the server and test it

Stop the running server (`Ctrl+C` in the terminal) and start it again so
it picks up the new `.env` values:

```bash
python manage.py runserver
```

Then, in your browser: go to the login page → **Forgot password?** →
enter an email address that belongs to a real registered account → **Send
Reset Link**. Check that inbox — the email should arrive within a few
seconds, sent from the Gmail address you configured.

If it doesn't arrive:
- Check the terminal running `manage.py runserver` for an error — a wrong
  App Password or typo in `EMAIL_HOST_USER` shows up there immediately.
- Check the recipient's spam folder.
- Double-check you used an **App Password**, not your regular Gmail
  password (Gmail will reject the regular one).

### Using a different email provider

Any standard SMTP provider works — just change `EMAIL_HOST` and
`EMAIL_PORT` in `.env`:

| Provider | EMAIL_HOST | EMAIL_PORT |
|----------|------------|------------|
| Gmail | `smtp.gmail.com` | `587` |
| Outlook/Microsoft 365 | `smtp.office365.com` | `587` |
| SendGrid | `smtp.sendgrid.net` | `587` |
| Zoho Mail | `smtp.zoho.com` | `587` |
| County's own mail server | ask your IT/mail admin | usually `587` or `465` |

`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` become that provider's own
username/password (or an API key, for services like SendGrid — check
their docs for the exact SMTP username to use with an API key).

### Deploying for real (production)

Don't rely on a `.env` file sitting on a shared server. Instead, set the
same variables as actual **system environment variables** on the
production server (or through your hosting provider's dashboard/secrets
manager), so they're not stored in a plain file at all.

## Who can register whom

| Path | Who can use it | Role created | Username | Password |
|------|-----------------|--------------|----------|----------|
| Login page → "Register here" | Anyone (public) | County Employee only | Chosen by the person registering | Chosen by the person registering |
| Members → "Register Member" | Administrators only | Employee, Technician, or Administrator | Chosen by the administrator | Default (`kwale2026`), must be changed on first login |

Usernames must be unique across the whole system (checked case-insensitively,
so `JDoe` and `jdoe` count as the same username) and may only contain
letters, digits, and `@/./+/-/_` — both forms show a clear error if the
chosen username is already taken.

This means employees can self-serve, while elevated roles (Technician,
Administrator) always go through an existing administrator — nobody can
grant themselves ICT access.

## Requirements

- Python 3.10+
- pip
- Pillow (installed automatically via `requirements.txt` — needed for
  profile picture uploads)

## Quick start — real deployment (recommended)

Use this path when setting the system up for actual use at the county —
it creates reference data (departments, ticket categories) and **one**
default administrator account, with no demo employees, technicians, or
sample tickets.

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply database migrations
python manage.py migrate

# 4. Create default departments, categories, and the one default admin account
python manage.py bootstrap
```

This prints the default administrator's username (`admin` unless you pass
`--username`) and password (`kwale2026`). Run the server:

```bash
python manage.py runserver
```

Sign in as that administrator at **http://127.0.0.1:8000/** — you'll be
required to set your own password immediately. After that, use the
**Members** tab to register every real employee, technician, and any
additional administrators. Each new member is given the default password
`kwale2026` and is required to set their own password the first time they
log in, exactly like the bootstrap admin account was.

You can customize the default admin's details:
```bash
python manage.py bootstrap --username jkamau --email jkamau@kwale.go.ke --first-name John --last-name Kamau
```

## Quick start — demo/testing dataset (optional)

If you just want to explore the system with realistic sample data (three
employees, two technicians, one admin, and five pre-populated tickets),
seed the demo dataset instead of `bootstrap`:

```bash
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

| Username | Role              | Department                        |
|----------|-------------------|------------------------------------|
| `amina`  | County Employee   | Finance & Economic Planning        |
| `peter`  | County Employee   | Public Works & Infrastructure      |
| `fatuma` | County Employee   | Trade & Investment                 |
| `james`  | ICT Technician    | ICT Department                     |
| `grace`  | ICT Technician    | ICT Department                     |
| `david`  | ICT Administrator | ICT Department (also superuser)    |

All demo accounts use password `kwale2026` and are **not** forced to
change it, so you can log in and explore immediately. Don't use this
dataset for a real deployment — use `bootstrap` instead, and register
real members through the Members page.

`david` can also access the built-in Django admin site at `/admin/`.

## Using MySQL instead of SQLite

The project defaults to SQLite so it runs with zero external setup. To use
MySQL, as specified in the project documentation:

1. Install MySQL server and create a database and user for the project.
2. Uncomment `mysqlclient` in `requirements.txt` and install it
   (`pip install mysqlclient` — this needs MySQL's client development
   headers installed on your system; see the
   [mysqlclient documentation](https://github.com/PyMySQL/mysqlclient) for
   your OS).
3. Set the following environment variables before running `manage.py`:

```bash
export USE_MYSQL=True
export DB_NAME=kwale_helpdesk
export DB_USER=your_mysql_user
export DB_PASSWORD=your_mysql_password
export DB_HOST=localhost
export DB_PORT=3306
```

4. Run `python manage.py migrate` and `python manage.py seed_demo_data` again
   against the new database.

## Project structure

```
kwale_helpdesk_system/
├── manage.py
├── requirements.txt
├── config/                    # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
└── helpdesk/                  # main application
    ├── models.py               # Department, Profile, Category, Ticket, Comment, AuditLog
    ├── views.py                 # role-based views for all three portals + member management
    ├── forms.py                 # includes registration, profile-edit, password-change forms
    ├── urls.py
    ├── admin.py                 # Django admin registration
    ├── context_processors.py    # exposes role flags to all templates
    ├── middleware.py            # forces a password change for default-password accounts
    ├── templatetags/
    │   └── helpdesk_extras.py   # status/priority CSS class filters
    ├── management/commands/
    │   ├── bootstrap.py         # real-deployment setup: reference data + one admin
    │   └── seed_demo_data.py    # demo/testing dataset only
    ├── templates/helpdesk/
    │   ├── base.html
    │   ├── staff_new_ticket.html
    │   ├── ticket_list.html     # shared by all four ticket-list views
    │   ├── ticket_detail.html
    │   ├── admin_dashboard.html
    │   ├── categories.html
    │   ├── manage_members.html
    │   ├── register_member.html
    │   ├── edit_member.html
    │   ├── edit_profile.html
    │   └── change_password.html
    ├── templates/registration/
    │   ├── login.html            # includes show/hide password toggle + register/forgot-password links
    │   ├── register.html         # public employee self-registration
    │   ├── password_reset.html
    │   ├── password_reset_done.html
    │   ├── password_reset_confirm.html
    │   ├── password_reset_complete.html
    │   ├── password_reset_email.html
    │   └── password_reset_subject.txt
    └── static/helpdesk/css/style.css
```

## Deploying to the county's server

For a production deployment:

1. Set `DJANGO_DEBUG=False` and a strong, random `DJANGO_SECRET_KEY`
   environment variable.
2. Set `DJANGO_ALLOWED_HOSTS` to the server's actual hostname(s).
3. Switch to MySQL as described above.
4. Run `python manage.py collectstatic` and serve `/static/` via your web
   server (e.g. Nginx) or a tool such as WhiteNoise. Serve `/media/`
   (profile pictures and ticket attachments) via your web server too —
   Django's development server only serves it automatically when
   `DEBUG=True`.
5. Run the app behind Gunicorn/uWSGI + Nginx rather than the development
   server (`manage.py runserver` is for local development only).

## Notes

- This implementation intentionally keeps authentication to Django's
  built-in session-based auth (username/password) rather than adding
  extra dependencies, matching the scope of the project documentation.
- The interactive HTML/JS demo delivered alongside this project uses the
  same visual design system and sample data, so the two are easy to
  compare side by side.
