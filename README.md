# Cutting Orders

![Онлайн заявки за рязане и кантиране](docs/banner.svg)

**English** | [Български](README.bg.md)

Online cutting and edge-banding orders for a furniture workshop, with client accounts, production tracking, background tasks and a REST API.

**Author:** Vanya Videva  
**Course:** Python Web - Django Advanced, SoftUni  
**Date:** December 2026

**Live site:** <https://56.228.135.126>

---

## About

Clients register, choose materials, enter parts with dimensions and edge banding, select processing and attach drawings. A submitted order receives a number and becomes read-only. The cutting Excel file is generated and emailed to the workshop in the background.

Workshop staff follow each order per material through configurable production stages. Clients see one simple status for the whole order and receive a message when it is ready.

The project is based on practical work in a furniture workshop. The Excel export follows the workshop's table format. The user interface is in Bulgarian.

> The aim is to reduce manual retyping of dimensions from paper forms and to make orders easier to check, prepare and track in production.

The first version was created for Python Web - Django Basics. Accounts, the workshop area, messages, Celery tasks, the REST API, the materials catalog and the deployment were added for Django Advanced.

## Demo Accounts

Two accounts are prepared on the live site:

| Role | Username | Password |
| --- | --- | --- |
| Client | `demo_client` | `test2026` |
| Workshop ("Цех") | `demo-workshop` | `test202602` |

- `demo_client` has one submitted order (`A-2026-0004`) in production and one draft. The draft contains a service that requires a drawing, so its submission is blocked until a drawing is attached.
- `demo-workshop` is assigned to that order as a worker and follows its progress.
- Both accounts use `@example.com` addresses. Password reset can be tested with a self-registered account and a real email address. The reset email is sent through Gmail SMTP.
- New registrations are added to the `Клиенти` group automatically.

The demo passwords are changed after the evaluation.

## Features

**Accounts**

- Registration with first and last name, email, phone and optional company.
- Login, logout, password change and password reset by email.
- Profile page with editable contact details. The username is shown as a disabled field.
- Account deletion with a confirmation page. Accounts with orders are protected and cannot be deleted.
- Phone numbers are normalized to `+359` and must be unique.

**Catalog**

- Materials with type, manufacturer, decor, thickness, board size and grain.
- Services with drawing requirements: not needed, recommended or required.
- Public catalog in two steps: material types with decor counts, then the decors of one type.
- Decor list loaded from the REST API, with manufacturer and grain filters, search and pages.
- Full table of all materials, searchable from the navigation bar.
- Create, edit and delete pages for materials and services, available to the `Цех` group.
- 296 Kronospan materials are included as fixtures.

**Orders**

- Orders belong to the logged-in client and start with contact details from the profile.
- Materials are chosen from a list filtered by type, manufacturer and decor.
- The selected material is locked in the part form.
- Parts include dimensions, quantity, grain direction, four edges, processing, euro-joints and notes.
- Parts and drawings can be added, edited and deleted while the order is a draft.
- The order review groups parts by material in a compact table.
- Multiple drawings can be attached: PDF, JPG and PNG, up to 5 MB per file.
- Material and service data are stored as snapshots, so later catalog changes do not alter submitted orders.

**Production checks**

- Parts must fit the usable board size after trimming.
- Size validation takes the selected grain direction into account.
- Materials with grain require a direction or an explicit "Без значение" selection.
- Standard euro-joints are allowed only for worktops with a part width of 600 mm.

**Submission**

- A confirmation page shows the order before submission.
- The client must confirm that dimensions, edges and processing have been checked.
- Submission is blocked if the order has no parts or a required drawing is missing.
- A warning is shown when a drawing is recommended but not attached.
- Submitted orders receive a number such as `A-2026-0001` and become read-only.
- The client receives a confirmation email and a message on the site.
- The Excel file is generated and emailed to the workshop by a Celery task.

**Workshop ("Цех")**

- List of submitted orders with progress per order and a filter by production stage.
- Order page with parts grouped by material, files and the history of each material.
- Stage change per material with an internal note. The change is recorded with the user and time.
- Assignment of workers to an order.
- Production stages managed through their own pages: list, create, edit and delete.
- Delivered materials are locked and cannot change stage again.

**Messages**

- Messages for submitted, received and ready orders.
- Filters for all, unread and read messages, with counts.
- Unread counter in the navigation bar.
- Messages can be opened, marked as read and deleted with confirmation.

**Order status for clients**

| Status | Meaning |
| --- | --- |
| Чернова | The order is still being edited. |
| В изпълнение | At least one material is not finished. |
| Готова за получаване | All materials are finished. |
| Предадена | All materials are delivered. |

The status is calculated by the custom `production_status` template filter, which is also used by the API.

## Background Tasks

Celery is used with Redis as the broker.

- `send_order_to_workshop`: generates the Excel file if needed and emails it to the workshop.
- `send_order_confirmation`: emails the client after submission.
- `delete_old_excel_files`: runs every night at 3:00 through Celery beat. Excel files older than `EXCEL_RETENTION_DAYS` (90) are deleted after the workshop email has been sent.

Tasks are queued with `transaction.on_commit`, so they start only after the order is saved. Email tasks retry automatically with backoff when SMTP fails.

When `CELERY_BROKER_URL` is empty, tasks run immediately inside Django (eager mode). Redis is not needed for local testing.

## REST API

The API is built with Django REST Framework. Its start page is linked in the site footer.

| Endpoint | Access | Content |
| --- | --- | --- |
| `/api/` | Everyone | Links to the endpoints |
| `/api/materials/` | Everyone | Catalog materials, 20 per page |
| `/api/orders/` | Logged-in users | The user's own orders with number, dates and status |

- Materials support `search` (decor code or name) and the filters `material_type`, `manufacturer` and `has_grain`.
- Example: `/api/materials/?material_type=LPDCH&has_grain=true&search=K0`
- Each material includes `detail_url`, the address of its page on the site.
- Orders use session authentication. Visitors receive `403`.
- All endpoints are read-only and use `ListAPIView` with `ModelSerializer`.
- The materials catalog pages use `/api/materials/` with JavaScript, so the API is part of the site.

Search in Cyrillic is case-sensitive when SQLite is used locally (`бадем` does not match "Бадем"). On the server, with PostgreSQL, the search is case-insensitive. Codes and Latin text are matched on both databases.

## Users and Permissions

- `User` is extended by `Profile` (one-to-one) with phone, company and favourite materials (many-to-many, managed in the admin site).
- Group `Клиенти`: view materials and services. Clients manage only their own orders, drafts, drawings and messages.
- Group `Цех`: catalog management, view and change submitted orders, production stages and stage history.
- The groups and their permissions are created by the management command `setup_groups`.
- Superusers have access to the Django admin site.

## Security and Data Protection

- SQL injection: all queries use the Django ORM, with no raw SQL.
- XSS: templates use autoescaping. The catalog JavaScript fills text with `textContent`.
- CSRF: all forms use CSRF tokens. Logout and all changes use POST.
- Parameter tampering: querysets are filtered by the owner, drafts are checked before editing, and workshop views require permissions. Other users' orders return `404`.
- Files: drawings and Excel files are served only through views that check the owner or the `Цех` permissions. Nginx returns `404` for `/media/`.
- Uploads are limited to PDF, JPG and PNG, up to 5 MB.
- Secrets are read from environment variables. `.env` is not committed.
- Production runs with `DEBUG` off, HTTPS redirect and secure cookies.
- The database and Redis are not published outside Docker. The application runs as a non-root user in its container.
- Password validators reject weak passwords and passwords similar to the user's data.

## Advanced Features

- Production stages per material, with row locks (`select_for_update`) inside `transaction.atomic`, in `workshop/services.py`.
- Readiness rule per order: an order is ready when all its materials are finished. Going back clears the ready time.
- Database constraints with custom messages: one initial stage, rules for ready and delivered stages, unique material variants.
- Conditional aggregation for the workshop list: total and finished materials per order with `Count(filter=Q(...))`.
- Data migration that seeds the stages and moves existing orders into the workshop.
- Celery eager fallback, `on_commit` queueing and automatic retries for email.
- Snapshots of material and service data stored as JSON in each part.
- Deployment with Docker Compose, gunicorn, nginx and a Let's Encrypt certificate for an IP address.

## Tech Stack

- Python 3.12
- Django 6.1.2
- Django REST Framework 3.18.3
- PostgreSQL 16 in production, SQLite locally
- Celery 5.7 with Redis 7
- openpyxl for Excel export
- gunicorn and nginx
- Docker Compose
- Bootstrap 5, custom CSS and plain JavaScript

## Repository Structure

- `accounts/`  
  Registration, login, profile, account deletion and password pages. `Profile` model, phone normalization in `utils.py` and the `setup_groups` command.
- `catalog/`  
  Materials and services: models, forms, CRUD views and the public catalog pages.
- `orders/`  
  Orders, parts and drawings. Submission, protected downloads, the `edge` template filter and the Excel cleanup task.
- `production/`  
  Excel file generation with openpyxl (`excel.py`).
- `workshop/`  
  Production stages, materials per order, stage history and workers. The `production_status` filter and `services.py`.
- `notifications/`  
  Site messages, email tasks and the unread counter context processor.
- `api/`  
  Serializers and API views.
- `cutting_orders/`  
  Settings, URLs, the Celery app, the abstract `TimeStampedModel` and the home view.
- `templates/`  
  Base and error pages, shared partials in `includes/` and page templates grouped by app.
- `static/`  
  Site styles, the catalog script `js/decor_list.js` and the favicon.
- `nginx/`, `Dockerfile`, `compose.yaml`  
  Production configuration.
- `docs/`  
  Images for this README.

## Local Setup

Python 3.12 and pip are required. No `.env` file, database server or Redis is needed for local testing.

1. Clone the repository:

   ```bash
   git clone https://github.com/Vanya2307/cutting-orders.git
   cd cutting-orders
   ```

2. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

3. Activate it using the command for your system.

   **Linux / macOS / WSL:**

   ```bash
   source .venv/bin/activate
   ```

   **Windows PowerShell:**

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   **Windows Command Prompt:**

   ```bat
   .venv\Scripts\activate.bat
   ```

4. Install the dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Apply the migrations:

   ```bash
   python manage.py migrate
   ```

6. Load the Kronospan materials:

   ```bash
   python manage.py loaddata kronospan-backs kronospan-lpdch-colors kronospan-lpdch-standart kronospan-mdf-feelness kronospan-worktops
   ```

7. Create the groups and their permissions:

   ```bash
   python manage.py setup_groups
   ```

8. Create an administrator for the Django admin site:

   ```bash
   python manage.py createsuperuser
   ```

9. Start the server and open <http://127.0.0.1:8000/>:

   ```bash
   python manage.py runserver
   ```

Without `.env`, the default configuration is used:

- `DEBUG` is on and only local addresses are allowed.
- SQLite is used. The database is created by `migrate`.
- Emails, including password reset, are printed in the terminal.
- Celery tasks run immediately, without Redis.
- Example addresses are used for the workshop and contact emails.

A workshop user is created by registering and then moving the user from `Клиенти` to `Цех` in the admin site.

### Tests

```bash
python manage.py test
```

21 tests cover the workshop service and permissions, the status filter, messages, the Excel cleanup task, accounts, phone normalization and the API.

### Celery with Redis (optional)

With Redis running locally, set `CELERY_BROKER_URL=redis://127.0.0.1:6379/0` in `.env`, then start the worker and beat in separate terminals:

```bash
celery -A cutting_orders worker --loglevel=info
celery -A cutting_orders beat --loglevel=info
```

## Environment Variables

All variables are optional locally. A sample file is included as `.env.example`.

| Variable | Purpose | Default without `.env` |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Secret key. Required when `DEBUG` is off. | Local development key |
| `DJANGO_DEBUG` | Debug mode | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | Local addresses |
| `POSTGRES_DB` | PostgreSQL database. Empty means SQLite. | Empty |
| `POSTGRES_USER`, `POSTGRES_PASSWORD` | PostgreSQL credentials | Empty |
| `POSTGRES_HOST`, `POSTGRES_PORT` | PostgreSQL address | `localhost`, `5432` |
| `DJANGO_HTTPS` | HTTPS settings behind nginx | `False` |
| `DJANGO_EMAIL_ENABLED` | Real email through Gmail SMTP | `False` (console) |
| `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD` | Gmail address and App password | Empty |
| `DJANGO_ORDERS_EMAIL` | Workshop address for new orders | `orders@example.com` |
| `DJANGO_CONTACT_EMAIL` | Reply-to address for clients | `office@example.com` |
| `CELERY_BROKER_URL` | Redis address. Empty means eager mode. | Empty |
| `DJANGO_SITE_URL` | Site address used in email links | `http://127.0.0.1:8000` |

To use a `.env` file locally, copy `.env.example` to `.env`. With `DJANGO_DEBUG=False`, `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` must also be set.

## Deployment

The live site runs on an AWS EC2 instance (Ubuntu, t4g.small) with Docker Compose.

| Service | Role |
| --- | --- |
| `db` | PostgreSQL 16 |
| `redis` | Celery broker |
| `web` | Django with gunicorn |
| `celery` | Background worker |
| `beat` | Scheduled tasks |
| `nginx` | HTTPS, static files and proxy to `web` |

- The HTTPS certificate is issued by Let's Encrypt for the server's IP address.
- Static files are collected into a shared volume and served by nginx.
- Uploaded drawings and Excel files are kept in a private volume and served only through Django views.
- The server `.env` contains the production values and is never committed.
- SSH access is limited to one IP address.

Update steps on the server:

```bash
git pull --ff-only
sudo docker compose build web celery beat
sudo docker compose run --rm web python manage.py migrate
sudo docker compose up -d
sudo docker compose exec web python manage.py collectstatic --noinput
sudo docker compose exec web python manage.py setup_groups
```

A database dump, a media archive and a copy of the server `.env` are saved before each update.

## Excel File

The export follows the working table used in the workshop.

| Column | Content |
| --- | --- |
| A | Reference number, restarting at 1 for each material |
| B | Material |
| C | Grain direction: `L`, `W` or empty |
| D | Part name |
| E, F | Length and width in mm |
| G | Quantity |
| H-K | Edges: L top, L bottom, W left, W right |
| L | Other notes |
| M | Material thickness in mm |
| N | Order number and contact name for labels |
| O | Processing and euro-joints |

Row 1 contains the order number, contact name, phone and submission date. Rows 2-3 contain headers. Two empty rows separate material groups.

Dimensions, quantities, edges and thicknesses are numeric. Unbanded edges are empty cells. Long material names and notes wrap within their cells.

## Known Behaviour

- A material moved back from a finished stage and then finished again sends a second "ready" message.
- Accounts with orders cannot be deleted. The client is asked to contact the workshop.
- The "ready" notice is a message on the site. No email is sent for it.
- Draft orders cannot be deleted.
- The contacts in the footer are example data.

## Future Work

- Decor photos in the catalog and on the material page, with a grid view.
- One "ready" message per order and an email when the order is ready.
- Pickup reminder for orders that wait too long.
- Account deactivation and anonymization for accounts with orders.
- Deleting draft orders.
- DXF drawings straight from AutoCAD.
- Dropdown navigation and material data from manufacturer feeds.

## Course Materials

Kalaydzhiev, D. Python Web - Django Basics. SoftUni, 2026.

Kalaydzhiev, D. Python Web - Django Advanced. SoftUni, 2026.

## Acknowledgments

This project was developed with the assistance of Claude (Anthropic).