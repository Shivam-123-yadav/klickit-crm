# KlickIT CRM — Multi-Branch Service & Repair Management

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white) ![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white) ![DRF](https://img.shields.io/badge/DRF-A30000?style=flat-square&logo=django&logoColor=white) ![Celery](https://img.shields.io/badge/Celery-37814A?style=flat-square&logo=celery&logoColor=white) ![Redis](https://img.shields.io/badge/Redis-DC382D?style=flat-square&logo=redis&logoColor=white) ![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=flat-square&logo=mysql&logoColor=white)

An internal CRM that runs the repair workflow across KlickIT's service branches. Every device that comes
in gets a **job sheet**. The job sheet moves through inspection, quotation, customer approval, repair,
billing and delivery. Customers receive email at each step, and every change is kept in a full audit history.

---

## Screenshots

<img width="100%" alt="Job sheet dashboard" src="https://github.com/user-attachments/assets/4b3769f9-bf87-46b7-b334-2c11d462f3c7" />
<p align="center"><em>Job sheet dashboard</em></p>

<img width="100%" alt="Job sheet detail" src="https://github.com/user-attachments/assets/e462a495-e23e-4591-9f65-bb80eb3dae79" />
<p align="center"><em>Job sheet detail</em></p>

<img width="100%" alt="Quotation and billing" src="https://github.com/user-attachments/assets/5ca2adaf-0323-44c1-9719-1b3b305ea6ca" />
<p align="center"><em>Quotation and billing</em></p>


---

## Features

**Multi-branch and roles**
- Multiple branches, each with its own users and job sheets
- Staff profiles with roles (e.g. Branch Manager, Engineer) and access to one or more branches

**Customers and products**
- Customer records linked to branches
- Product / device records with images
- Received-items checklist at intake

**Job sheet lifecycle**
```
Open ─► Initial check ─► Quotation ─► Customer approval ─► Service / repair
     ─► Billing ─► Delivered / Closed      (or "Returned without repair")
```
- Initial inspection details and service information
- Spare parts used and component-wise charges
- Quotations with line items, revision history and an approval flow (including approve-by-email)
- GST-aware billing and printable service reports
- Job sheet search

**Audit trail**
- `JobSheetHistory`, `QuotationHistory` and `RemarkHistory` record who changed what and when
- Internal remarks visible only to staff

**Notifications**
- Customer emails at every major step: job created, quotation sent, approved, delivered, closed
- Sent asynchronously through **Celery + Redis**, with automatic retries (`max_retries=5`)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Async jobs | Celery, Redis (broker) |
| Database | MySQL |
| Frontend | Django templates, HTML, CSS, JavaScript (calls DRF endpoints) |
| Ops | Shell scripts to start, stop and check Celery workers |

---

## Architecture

```
Browser (templates + JS)
      │  fetch()
      ▼
Django views + DRF API  ──►  MySQL
      │
      │ .delay()
      ▼
Celery worker  ◄── Redis broker
      │
      └─► transactional email to customer
```

### Core models

`Branch`, `UserProfile`, `CustomerInformations`, `CustomerBranch`, `ProductInformations`,
`ProductImage`, `ReceivedItems`, `JobSheet`, `InitialCheckInformation`, `ServiceInformation`,
`ServiceSparePart`, `Quotation`, `QuotationComponentCharge`, `BillingInformation`, `ComponentCharge`,
`InternalRemark`, plus the history tables.

### Sample API endpoints

| Endpoint | Purpose |
|---|---|
| `api/branch-users/` | Users of the current branch |
| `api/job-sheet/<id>/remarks/` | Remarks on a job sheet |
| `api/job-sheet/<id>/spare-parts/` | Spare parts used |
| `api/jobsheet/<id>/component-charges/` | Component charges |
| `api/quotations/fetch-components/` | Quotation line items |
| `api/internal-remarks/` | Staff-only remarks |

---

## Project Structure

```
myproject/
  settings.py     Django + Celery configuration
  celery.py       Celery app
myapp/
  models.py       Domain models
  views.py        Pages and API views
  serializers.py  DRF serializers
  tasks.py        Celery email tasks (with retries)
  utils/          Job sheet, quotation and billing helpers
  templates/
scripts/          crm_start_celery.sh, crm_stop_celery.sh, crm_status_celery.sh
```

---

## Local Setup

**Prerequisites:** Python 3.10+, pip, MySQL, Redis

```bash
git clone https://github.com/Shivam-123-yadav/klickit-crm.git
cd klickit-crm

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install django djangorestframework celery redis mysqlclient pytz
```

### Configuration

Secrets are read from environment variables, never committed. Copy the template and fill it in:

```bash
cp .env.example .env
```

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django cryptographic signing key |
| `DJANGO_DEBUG` | `True` locally, `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames, e.g. `localhost,127.0.0.1` |

Database credentials are set in `DATABASES` in `myproject/settings.py`. Celery uses
`redis://localhost:6379/1` by default.

### Run

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ (admin panel at `/admin/`).

Start the Celery worker in a second terminal:

```bash
celery -A myproject worker -l info
```

---

## Author

**Shivam Yadav** — Python / Django Developer · [GitHub](https://github.com/Shivam-123-yadav)
