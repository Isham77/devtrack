# DevTrack

A small backend API for tracking engineering issues, like a stripped-down GitHub Issues. Engineers are stored as **reporters**, and they file **issues** with a status and a priority. Everything is returned as JSON and can be tested in Postman.

Built with Python and Django. Data is stored in two JSON files, `reporters.json` and `issues.json`, not in a database.

## How to run

Needs Python 3.10 or later.

```bash
git clone https://github.com/Isham77/devtrack.git
cd devtrack

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
python manage.py runserver
```

The API is now running at `http://127.0.0.1:8000/api/`.

Django will print a warning about unapplied migrations. You can ignore it: DevTrack does not use the database. To hide it, run `python manage.py migrate` once.

## Project structure

```
devtrack/
├── manage.py
├── reporters.json        # reporter data
├── issues.json           # issue data
├── devtrack/
│   ├── settings.py       # "issues" is registered in INSTALLED_APPS
│   └── urls.py           # sends every api/ URL to issues/urls.py
└── issues/
    ├── models.py         # OOP classes: BaseEntity, Reporter, Issue, CriticalIssue, LowPriorityIssue
    ├── views.py          # the endpoints
    └── urls.py           # reporters/ and issues/ routes
```

## Data model

**Reporter**: `id`, `name`, `email`, `team`

**Issue**: `id`, `title`, `description`, `status`, `priority`, `reporter_id`, `created_at`

- `status` is one of `open`, `in_progress`, `resolved`, `closed`
- `priority` is one of `low`, `medium`, `high`, `critical`
- One reporter can file many issues (1:many). Each issue stores the `reporter_id` of the person who filed it.

## OOP design (`issues/models.py`)

| Class | What it does |
|---|---|
| `BaseEntity` | Abstract base class (`ABC`). Declares `validate()` as an `@abstractmethod` and gives every child a shared `to_dict()`. |
| `Reporter(BaseEntity)` | Checks that the name and team are not empty and the email contains `@`. |
| `Issue(BaseEntity)` | Checks that the title is not empty, the status and priority are allowed values, and `reporter_id` is an integer. `describe()` returns `"title [priority]"`. |
| `CriticalIssue(Issue)` | Overrides `describe()`: `"[URGENT] title — needs immediate attention"` |
| `LowPriorityIssue(Issue)` | Overrides `describe()`: `"title — low priority, handle when free"` |

`POST /api/issues/` creates a `CriticalIssue` for critical priority, a `LowPriorityIssue` for low, and a plain `Issue` for medium and high. It calls `validate()`, saves `to_dict()` to the file, and returns `to_dict()` plus `describe()` as `message`.

## Endpoints

| Method | URL | What it does | Success | Errors |
|---|---|---|---|---|
| POST | `/api/reporters/` | Create a new reporter | 201 | 400 |
| GET | `/api/reporters/` | Get all reporters | 200 | |
| GET | `/api/reporters/?id=1` | Get one reporter by ID | 200 | 400, 404 |
| POST | `/api/issues/` | Create a new issue | 201 | 400 |
| GET | `/api/issues/` | Get all issues | 200 | |
| GET | `/api/issues/?id=1` | Get one issue by ID | 200 | 400, 404 |
| GET | `/api/issues/?status=open` | Get all issues with that status | 200 | 400 |

Any other method (for example DELETE) returns `405 Method not allowed`.

### POST /api/reporters/

```json
{
  "id": 1,
  "name": "Asha Rao",
  "email": "asha@example.com",
  "team": "backend"
}
```

Returns `201 Created` with the saved reporter. `id` is optional: if you leave it out, the next free number is used.

### POST /api/issues/

Request:

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1
}
```

Response `201 Created`:

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1,
  "created_at": "2026-12-05 18:44:18.584215",
  "message": "[URGENT] Login button not working on mobile — needs immediate attention"
}
```

### Error responses

Every error has the same shape: `{"error": "..."}`.

| Status | When | Example |
|---|---|---|
| 400 Bad Request | Validation fails, a field is missing, the body is not valid JSON, the id already exists, `reporter_id` does not exist, or `?id=` / `?status=` has a bad value | `{"error": "Title cannot be empty"}` |
| 404 Not Found | No record has that ID | `{"error": "Issue not found"}` |
| 405 Method Not Allowed | Any method other than GET or POST | `{"error": "Method not allowed"}` |

## Testing in Postman

Import `DevTrack.postman_collection.json` into Postman (**Import**, then pick the file). It contains every endpoint plus failure cases. Run the requests from top to bottom, because issues need reporter 1 to exist.

Tips:

- Keep the trailing slash: `/api/issues/`, not `/api/issues`.
- For POST, choose **Body → raw → JSON**.
- To start again with empty data, set both `reporters.json` and `issues.json` back to `[]`.

### Screenshots

**Success: POST /api/issues/ returns 201 Created**

![Create issue success](screenshots/create-issue-201.png)

**Failure: POST /api/issues/ with an empty title returns 400 Bad Request**

![Create issue validation error](screenshots/create-issue-400.png)

**Failure: GET /api/issues/?id=99 returns 404 Not Found**

![Issue not found](screenshots/get-issue-404.png)

## Design decision: check that the reporter exists before saving an issue

Each issue stores a `reporter_id`, which is the "many" side of the 1:many relationship. If the API accepted any number there, it could save issues that point to a reporter who does not exist, and nobody could tell who filed them. So `POST /api/issues/` looks up `reporter_id` in `reporters.json` and returns `400` if it is not found.

The check sits in the view, not in `Issue.validate()`. `validate()` only checks the object's own values (title, status, priority), so the classes in `models.py` never read files and can be reused or tested without them. Checks that need stored data belong in the view, which already reads the JSON files.
