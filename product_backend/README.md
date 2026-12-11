# product-backend
![Python 3.14+](https://img.shields.io/badge/python-3.14+-blue.svg)
![Django 5.2+](https://img.shields.io/badge/django-5.2+-green.svg)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)



## Production Setup

* `uv venv` เพื่อสร้าง virtual environment
* `uv sync --no-dev` เพื่อติดตั้ง dependencies

### Production settings

`wsgi.py`, `asgi.py` และ `Dockerfile` ใช้ `product_backend.settings.production` เป็นค่าเริ่มต้น ส่วน `manage.py` ใช้ `product_backend.settings.settings` สำหรับ development

ทุก environment variable ต้องขึ้นต้นด้วย `DJANGO_` (ดู `.env.example`)

* `DJANGO_SECRET_KEY` ต้องตั้งเสมอ ถ้าไม่ตั้ง app จะไม่ start
* `DJANGO_ALLOWED_HOSTS` ค่าเริ่มต้นคือ `example.com`
* `DJANGO_CONN_MAX_AGE` ค่าเริ่มต้น `60` วินาที
* `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS` (ค่าเริ่มต้น `60`), `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `DJANGO_SECURE_HSTS_PRELOAD` ค่าเริ่มต้นเปิดทั้งหมด ให้เพิ่ม `DJANGO_SECURE_HSTS_SECONDS` เป็น `31536000` เมื่อยืนยันว่า HTTPS ใช้ได้ทุก subdomain แล้ว

ตรวจ settings ก่อน deploy:

```bash
DJANGO_SETTINGS_MODULE=product_backend.settings.production DJANGO_SECRET_KEY=... python manage.py check --deploy
```

## Development Setup

* `uv venv` เพื่อสร้าง virtual environment
* `uv sync` เพื่อติดตั้ง dependencies พร้อม dev-dependencies
* `python manage.py startapp app_name` เพื่อสร้างแอพใหม่
* `python manage.py makemigrations` เพื่อสร้าง migration files
* `python manage.py migrate` เพื่อ apply migrations ลงฐานข้อมูล
* `python manage.py createsuperuser` เพื่อสร้าง superuser สำหรับเข้า admin
* `python manage.py runserver` เพื่อรัน development server
* `python manage.py shell` เพื่อเข้า shell ของ Django
* `uv run mypy .` เพื่อตรวจ type (ใช้ django-stubs)

### User model

project ใช้ `users.User` (สืบทอดจาก `AbstractUser`) เป็น `AUTH_USER_MODEL` ตั้งแต่เริ่ม ถ้าต้องการเพิ่ม field ให้แก้ที่ `users/models.py` แล้วรัน `makemigrations` อ้างถึง user ผ่าน `get_user_model()` หรือ `settings.AUTH_USER_MODEL` อย่า import `django.contrib.auth.models.User` ตรงๆ


## Celery Setup

### Requirements
* Redis server running (Default: redis://localhost:6379/0)

### Running Celery
* `celery -A product_backend worker -l INFO` เพื่อรัน celery worker
* การรัน worker ตามชื่อคิว: `celery -A product_backend worker -n worker_name@%%n -Q queue_name --concurrency=10 --max-tasks-per-child=1000 -l INFO`
    * `-n worker_name@%%n`: กำหนดชื่อ worker
    * `-Q queue_name`: กำหนดชื่อคิวที่ worker จะรับงาน
    * `--concurrency=10`: กำหนดจำนวน worker processes
    * `--max-tasks-per-child=1000`: กำหนดจำนวนงานสูงสุดที่ worker จะทำก่อนรีสตาร์ท


### Running Celery Beat
* `celery -A product_backend beat -l INFO` เพื่อรัน celery beat สำหรับ scheduled tasks
* หรือรันรวมกับ worker: `celery -A product_backend worker --beat -l INFO`

#### การตั้งค่า Schedule Tasks
* ตั้งค่า schedule ใน CELERY_BEAT_SCHEDULE ที่ settings.py
* สามารถกำหนดเวลาได้ทั้งแบบ interval และ crontab
* ตัวอย่าง:
        ```python
        CELERY_BEAT_SCHEDULE = {
            'task-every-30-seconds': {
                'task': 'your_task',
                'schedule': 30.0,
            },
            'task-every-morning': {
                'task': 'your_task',
                'schedule': crontab(hour=7, minute=30),
            },
        }
        ```


### Environment Variables
* `DJANGO_REDIS_URL` - Redis connection URL (Default: redis://localhost:6379/0)
* `DJANGO_CELERY_TASK_ALWAYS_EAGER` - Run tasks immediately for testing (Default: False)


## Local services

`docker compose -f devtools/compose.yml up -d` เพื่อรัน PostgreSQL และ Redis สำหรับ development แล้วตั้ง `DJANGO_DATABASE_URL` ตามตัวอย่างใน `.env.example`

## Docker

* `docker build -t product-backend .` เพื่อ build image (ติดตั้ง dependencies กลุ่ม `prod` ซึ่งมี gunicorn)
* container ใช้ `product_backend.settings.production` และไม่อ่านไฟล์ `.env` ให้ส่ง environment variables ผ่าน `docker run -e` หรือ `--env-file`

## CI

GitHub Actions (`.github/workflows/ci.yml`) รัน ruff, mypy, ตรวจ migrations ที่ยังไม่ได้สร้าง, pytest บน PostgreSQL และ Redis และทดลอง build Docker image
