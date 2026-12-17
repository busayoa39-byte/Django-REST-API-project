# Django REST task processing API

A local example of an authenticated API that queues synthetic message processing with Celery and Redis. It does **not** send email or call external services.

## Requirements

- Python 3.11 or newer
- Docker Desktop (or a local Redis server)

## Start locally

In the project directory, open three terminals.

**Terminal 1 — install and start Redis:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
docker compose up -d redis
```

**Terminal 2 — initialize Django and run the API:**

```powershell
.venv\Scripts\Activate.ps1
$env:ALLOWED_PROCESS_EMAILS = "busayoa39@gmail.com"
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```

**Terminal 3 — run a Celery worker:**

```powershell
.venv\Scripts\Activate.ps1
celery -A config worker --loglevel=INFO --pool=solo
```

The `--pool=solo` option is suitable for a simple Windows development setup. On macOS/Linux, use `celery -A config worker --loglevel=INFO`.

## Authenticate and call the API

Obtain a token with the Django username/password:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/token/ -ContentType 'application/json' -Body '{"username":"YOUR_USERNAME","password":"YOUR_PASSWORD"}'
```

Only email addresses listed in `ALLOWED_PROCESS_EMAILS` can be submitted. The default allowed address is `busayoa39@gmail.com`; override the environment variable to change it. If it is explicitly set to an empty value, submissions are rejected. The job title defaults to `abj dev environment`; callers may pass a different `job_title` if desired.

Use the returned token for a request:

```powershell
$token = 'YOUR_TOKEN'
$headers = @{ Authorization = "Token $token" }
$body = @{ email = 'busayoa39@gmail.com'; job_title = 'abj dev environment'; message = 'Please process this synthetic message.' } | ConvertTo-Json
$submitted = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/process/ -Headers $headers -ContentType 'application/json' -Body $body
$submitted
```

Poll status (replace the task ID with the returned value):

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/api/status/$($submitted.task_id)/" -Headers $headers
```

Expected states are `PENDING`, `STARTED`, `SUCCESS`, and `FAILURE`. The synthetic result includes the message length, the email domain, and a short summary. Status is stored in the Django database so ownership is checked against the authenticated user on every poll.

## Run automated tests

```powershell
py manage.py test
```

The tests mock the Celery enqueue call, so they need neither Redis nor a running worker. They cover invalid input, allowlist rejection, accepted submission and task ownership, a second user's denied status request, and authentication requirements.

## Security and local-use notes

- Both endpoints require DRF token authentication.
- A task ID is not treated as authorization. The status query requires both the task ID and `owner=request.user`; unknown and other-user IDs both return 404.
- This scaffold uses SQLite and a development-only default secret key. Set `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=0` for a deployed environment, configure a production database, HTTPS, and appropriate host settings.
- Redis must be reachable when submitting a job. If queue submission fails, the API returns 503 and records the failed enqueue attempt.
