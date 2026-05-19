# Klickit CRM - Customer Relationship Management System

A comprehensive, enterprise-grade Customer Relationship Management (CRM) platform built with Django. Designed to streamline business operations across multiple branches with integrated sales, billing, inventory, and service management capabilities.

---

<img width="1920" height="958" alt="image" src="https://github.com/user-attachments/assets/4b3769f9-bf87-46b7-b334-2c11d462f3c7" />




<img width="1913" height="1005" alt="image" src="https://github.com/user-attachments/assets/e462a495-e23e-4591-9f65-bb80eb3dae79" />


<img width="1918" height="1005" alt="image" src="https://github.com/user-attachments/assets/5ca2adaf-0323-44c1-9719-1b3b305ea6ca" />

## 📋 Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Project Structure](#project-structure)
- [Database Models](#database-models)
- [Celery Task Queue](#celery-task-queue)
- [Deployment](#deployment)
- [Security Considerations](#security-considerations)
- [Troubleshooting](#troubleshooting)
- [Support](#support)
- [License](#license)

---

## ✨ Features

### Core Management Modules

- **Multi-Branch Management**
  - Support for multiple branches/offices with independent configurations
  - Branch-specific settings, images, and contact information
  - Role-based access control per branch

- **Sales & Billing System**
  - Complete sales order management
  - Automated invoice generation
  - Payment tracking and reconciliation
  - Tax calculation and GST support

- **Inventory Management**
  - Product catalog and stock tracking
  - Real-time inventory updates
  - Low-stock alerts and reorder management
  - Supplier management

- **Service Management**
  - Service scheduling and tracking
  - Service quotations and pricing
  - Job sheet creation and status monitoring
  - Service team assignment and scheduling

- **Distribution Management**
  - Order fulfillment and channel management
  - Distribution network tracking
  - Delivery status monitoring
  - Partner/channel management

- **Job Sheet System**
  - Comprehensive job tracking workflow
  - Quote generation and approval process
  - Billing integration
  - Email notifications for status updates
  - Document generation (PDF quotations and invoices)

### Technical Features

- **REST API**
  - RESTful API endpoints for all major operations
  - Django REST Framework integration
  - Serializers for data validation and transformation
  - Comprehensive API documentation

- **User & Permission Management**
  - User profiles with role-based access
  - Branch-specific visibility controls
  - Granular permission system
  - Activity logging and audit trail

- **Automated Notifications**
  - Email notifications for job status updates
  - Job closure confirmation emails
  - Quotation approval notifications
  - Celery-based asynchronous email delivery

- **Task Queue Processing**
  - Celery integration for background tasks
  - Scheduled task execution
  - Email sending and PDF generation
  - Long-running operation handling

---

## 🛠️ Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| **Backend Framework** | Django | 5.1.7 |
| **Python Version** | Python | 3.10+ |
| **Database** | PostgreSQL/MySQL | Latest |
| **REST API** | Django REST Framework | - |
| **Task Queue** | Celery | - |
| **Message Broker** | Redis/RabbitMQ | - |
| **Web Server** | Gunicorn | - |
| **CORS Handler** | Django CORS Headers | - |
| **Frontend** | HTML5, CSS3, JavaScript | - |
| **PDF Generation** | ReportLab, WeasyPrint | - |
| **Image Processing** | Pillow, face_recognition | - |

---

## 💻 System Requirements

### Minimum Requirements
- Python 3.10 or higher
- PostgreSQL 12+ or MySQL 8+
- Redis 6+ (for Celery)
- 2GB RAM
- 500MB disk space

### Recommended Requirements
- Python 3.11 or higher
- PostgreSQL 14+ or MySQL 8.0.30+
- Redis 7+
- 4GB RAM
- 1GB disk space

---

## 🚀 Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/klickit-solutions/klickit-crm.git
cd klickit-crm
```

### Step 2: Create Virtual Environment

```bash
# Using venv
python -m venv env

# Activate virtual environment
# On Windows:
env\Scripts\activate
# On macOS/Linux:
source env/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Create Environment Configuration

```bash
# Create .env file in project root
cp .env.example .env

# Edit .env with your settings
nano .env  # or use your preferred editor
```

### Step 5: Database Configuration

```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser account
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic --noinput
```

### Step 6: Load Initial Data (Optional)

```bash
python manage.py loaddata initial_data.json
```

---

## ⚙️ Configuration

### Environment Variables (.env)

```env
# Database
DATABASE_ENGINE=django.db.backends.postgresql
DATABASE_NAME=klickit_crm
DATABASE_USER=your_db_user
DATABASE_PASSWORD=your_db_password
DATABASE_HOST=localhost
DATABASE_PORT=5432

# Email Configuration
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password

# Redis/Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Django Security
SECRET_KEY=your_secret_key_here
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,127.0.0.1

# AWS S3 (optional)
USE_S3=False
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_STORAGE_BUCKET_NAME=your_bucket_name
```

### Django Settings

Key configuration in [myproject/settings.py](myproject/settings.py):

- **INSTALLED_APPS**: List of installed Django applications
- **MIDDLEWARE**: Request/response processing middleware
- **DATABASES**: Database configuration
- **REST_FRAMEWORK**: DRF settings and authentication
- **CELERY_**: Task queue configuration

---

## 📱 Usage

### Running the Development Server

```bash
# Start Django development server
python manage.py runserver

# Access application
# Web: http://localhost:8000
# Admin Panel: http://localhost:8000/admin
```

### Running Celery Workers

```bash
# Terminal 1: Start Celery worker
celery -A myproject worker -l info

# Terminal 2: Start Celery Beat (scheduler)
celery -A myproject beat -l info

# Terminal 3: Monitor Celery tasks (optional)
celery -A myproject events
```

### Admin Panel Access

1. Navigate to `http://localhost:8000/admin`
2. Login with superuser credentials
3. Manage:
   - Branches and locations
   - Users and permissions
   - Products and inventory
   - Job sheets and quotations
   - Service orders

---

## 📡 API Documentation

### Available Endpoints

Base URL: `http://localhost:8000/api/`

#### Branches
- `GET /api/branches/` - List all branches
- `POST /api/branches/` - Create new branch
- `GET /api/branches/<id>/` - Get branch details
- `PUT /api/branches/<id>/` - Update branch
- `DELETE /api/branches/<id>/` - Delete branch

#### Users & Profiles
- `GET /api/users/` - List users
- `POST /api/users/` - Create user
- `GET /api/profile/` - Get current user profile
- `PUT /api/profile/` - Update profile

#### Job Sheets
- `GET /api/jobsheets/` - List job sheets
- `POST /api/jobsheets/` - Create job sheet
- `GET /api/jobsheets/<id>/` - Get job sheet details
- `PUT /api/jobsheets/<id>/` - Update job sheet
- `POST /api/jobsheets/<id>/close/` - Close job sheet

#### Quotations
- `GET /api/quotations/` - List quotations
- `POST /api/quotations/` - Create quotation
- `POST /api/quotations/<id>/approve/` - Approve quotation
- `POST /api/quotations/<id>/send-email/` - Send via email

### Authentication

Most endpoints require authentication:

```bash
# Using Bearer Token
curl -H "Authorization: Bearer your_token" \
     http://localhost:8000/api/branches/
```

---

## 📁 Project Structure

```
klickit-crm/
├── myproject/              # Django project settings
│   ├── settings.py        # Main configuration
│   ├── urls.py            # URL routing
│   ├── celery.py          # Celery configuration
│   ├── asgi.py            # ASGI configuration
│   └── wsgi.py            # WSGI configuration
├── myapp/                  # Main application
│   ├── models.py          # Data models (Branch, User, JobSheet, etc.)
│   ├── views.py           # View functions and classes
│   ├── serializers.py     # DRF serializers
│   ├── urls.py            # App-level URL routing
│   ├── admin.py           # Admin interface configuration
│   ├── tasks.py           # Celery tasks
│   ├── tasks_bks.py       # Backup tasks
│   ├── tests.py           # Unit tests
│   ├── utils/             # Utility modules
│   │   └── billing_Api.py # Billing API utilities
│   ├── migrations/        # Database migrations
│   └── templates/         # HTML templates
├── static/                # Static files (CSS, JS, images)
├── media/                 # User-uploaded files
│   ├── branch_images/     # Branch logos/images
│   └── images/            # Product/item images
├── scripts/               # Deployment scripts
│   ├── crm_start_celery.sh
│   ├── crm_stop_celery.sh
│   └── crm_status_celery.sh
├── env/                   # Python virtual environment
├── manage.py              # Django management utility
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

---

## 🗄️ Database Models

### Core Models

#### Branch
- Multi-location/office support
- Service, sales, and distribution interests
- Contact information and images
- Active status tracking

#### UserProfile
- Extended user information
- Branch assignment and primary branch
- Role and permission management
- Restricted viewing options

#### JobSheet
- Service/work order tracking
- Status workflow management
- Technician assignment
- Billing information

#### Quotation
- Quote generation for jobs
- Approval workflow
- Email delivery tracking
- Conversion to invoice

#### Services/Products
- Service/product catalog
- Pricing information
- Category management
- Stock tracking

---

## ⚙️ Celery Task Queue

### Configured Tasks

#### Email Tasks
```python
# Send job closure confirmation
send_jobsheet_closure_email()

# Send quotation approval notification
send_quotation_approval_email()

# Send job status update
send_status_update_email()
```

#### Billing Tasks
```python
# Generate invoices
generate_invoice()

# Calculate billing amounts
process_billing()
```

#### Periodic Tasks
```python
# Scheduled via Celery Beat
- Daily status report
- Weekly invoice summary
- Monthly reconciliation
```

### Running Tasks

```bash
# Monitor task execution
python manage.py shell
>>> from myapp.tasks import send_jobsheet_closure_email
>>> send_jobsheet_closure_email.delay(jobsheet_id)

# Check task status
>>> from celery.result import AsyncResult
>>> AsyncResult(task_id).status
```

---

## 🚢 Deployment

### Using Gunicorn

```bash
# Install Gunicorn (included in requirements.txt)
gunicorn myproject.wsgi:application --bind 0.0.0.0:8000

# With workers
gunicorn myproject.wsgi:application \
    --workers 4 \
    --worker-class sync \
    --bind 0.0.0.0:8000 \
    --timeout 60
```

### Using Docker (Optional)

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN python manage.py collectstatic --noinput

CMD ["gunicorn", "myproject.wsgi:application", "--bind", "0.0.0.0:8000"]
```

### Production Checklist

- [ ] Set `DEBUG = False` in settings.py
- [ ] Configure real `SECRET_KEY`
- [ ] Update `ALLOWED_HOSTS`
- [ ] Configure database to production DB
- [ ] Set up SSL/HTTPS
- [ ] Configure email backend properly
- [ ] Set up Redis for Celery
- [ ] Configure static/media file serving
- [ ] Enable CSRF protection
- [ ] Set up logging
- [ ] Configure backups

---

## 🔒 Security Considerations

### Critical Security Measures

1. **Secret Key Management**
   ```python
   # NEVER commit SECRET_KEY to version control
   SECRET_KEY = os.getenv('SECRET_KEY')
   ```

2. **Debug Mode**
   ```python
   # Disable in production
   DEBUG = os.getenv('DEBUG', False)
   ```

3. **Database Credentials**
   - Store in environment variables
   - Use strong passwords
   - Restrict database access

4. **Email Credentials**
   - Use application-specific passwords
   - Implement rate limiting
   - Log email sending activities

5. **HTTPS/SSL**
   - Enable in production
   - Use secure cookies
   - Configure security headers

6. **CORS Configuration**
   - Limit CORS to trusted domains
   - Review `CORS_ALLOWED_ORIGINS`

7. **Authentication & Authorization**
   - Use Django's permission system
   - Implement role-based access control
   - Regular security audits

---

## 🐛 Troubleshooting

### Common Issues

#### Issue: Database Connection Error
```
Error: could not connect to server
```

**Solution:**
- Verify database is running
- Check DATABASE_* environment variables
- Ensure credentials are correct
- Test connection: `psql -U user -d database -h localhost`

#### Issue: Celery Tasks Not Running
```
Error: No route found
```

**Solution:**
- Ensure Redis is running
- Start Celery worker: `celery -A myproject worker -l info`
- Check CELERY_BROKER_URL setting
- Review Celery logs for errors

#### Issue: Email Not Sending
```
Error: SMTP Connection failed
```

**Solution:**
- Verify EMAIL_* settings
- Check email credentials in .env
- Ensure less secure app access enabled (Gmail)
- Test SMTP connection manually
- Check firewall/port settings

#### Issue: Static Files Not Found
```
Error: 404 Not Found
```

**Solution:**
- Run: `python manage.py collectstatic --noinput`
- Configure web server static file serving
- Verify STATIC_URL and STATIC_ROOT settings

---

## 📞 Support

### Getting Help

- **Documentation**: Review this README and inline code comments
- **Issue Tracker**: Open issues on GitHub
- **Email Support**: support@klickitsolutions.in
- **Live Demo**: https://crm.klickitsolutions.in

### Bug Reporting

Please include:
- Step-by-step reproduction instructions
- Expected vs. actual behavior
- Python and Django versions
- Error traceback/logs
- Screenshots if applicable

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Contributors

- **Klickit Solutions Team**
- Special thanks to the Django and DRF communities

---

## 📊 Version History

- **v1.0.0** (2026-05-19) - Initial release
  - Multi-branch CRM functionality
  - Sales and billing system
  - Service management
  - Job sheet workflow
  - REST API implementation
  - Celery task integration

---

**Last Updated**: May 19, 2026  
**Project Status**: Active & Maintained

---

### Quick Start Summary

```bash
# Clone & setup
git clone https://github.com/klickit-solutions/klickit-crm.git
cd klickit-crm
python -m venv env
source env/bin/activate  # or env\Scripts\activate on Windows
pip install -r requirements.txt

# Configure
cp .env.example .env
nano .env  # Edit with your settings

# Initialize
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

# In another terminal, start Celery
celery -A myproject worker -l info
```

Visit `http://localhost:8000/admin` to get started!
