import json

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from issues.models import CriticalIssue, Issue, LowPriorityIssue, Reporter

REPORTERS_FILE = 'reporters.json'
ISSUES_FILE = 'issues.json'


# ---------------------------------------------------------------------------
# Helpers: JSON files and request data
# ---------------------------------------------------------------------------

def read_data(filename):
    """Return the list stored in a JSON file next to manage.py."""
    path = settings.BASE_DIR / filename
    if not path.exists():
        return []
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    return json.loads(text) if text.strip() else []


def write_data(filename, records):
    """Save the whole list back to the JSON file."""
    path = settings.BASE_DIR / filename
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(records, f, indent=2, ensure_ascii=False)


def read_body(request):
    """Turn the JSON body of a POST request into a dict."""
    try:
        data = json.loads(request.body)
    except ValueError:
        raise ValueError('Request body must be valid JSON')
    if not isinstance(data, dict):
        raise ValueError('Request body must be a JSON object')
    return data


def check_required(data, fields):
    """Raise ValueError if any of the fields is missing from the request body."""
    missing = [field for field in fields if field not in data]
    if missing:
        raise ValueError(f"Missing field(s): {', '.join(missing)}")


def assign_id(data, records):
    """Use the id the client sent, or the next free number if none was sent."""
    if 'id' not in data:
        return max((record['id'] for record in records), default=0) + 1
    new_id = data['id']
    if type(new_id) is not int or new_id < 1:
        raise ValueError('id must be a positive integer')
    if any(record['id'] == new_id for record in records):
        raise ValueError(f'id {new_id} already exists')
    return new_id


def get_id_param(request):
    """Read ?id= from the URL as an integer."""
    try:
        return int(request.GET.get('id'))
    except ValueError:
        raise ValueError('id must be an integer')


def method_not_allowed():
    return JsonResponse({'error': 'Method not allowed'}, status=405)


# ---------------------------------------------------------------------------
# /api/reporters/
# ---------------------------------------------------------------------------

@csrf_exempt  # Postman sends no CSRF token, so Django would block POST with 403
def reporters_api(request):
    if request.method == 'POST':
        return create_reporter(request)
    if request.method == 'GET':
        if request.GET.get('id') is not None:
            return get_reporter(request)
        return list_reporters(request)
    return method_not_allowed()


def create_reporter(request):
    """POST /api/reporters/"""
    all_reporters = read_data(REPORTERS_FILE)
    try:
        data = read_body(request)
        check_required(data, ['name', 'email', 'team'])
        reporter = Reporter(
            id=assign_id(data, all_reporters),
            name=data['name'],
            email=data['email'],
            team=data['team'],
        )
        reporter.validate()
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)

    all_reporters.append(reporter.to_dict())
    write_data(REPORTERS_FILE, all_reporters)
    return JsonResponse(reporter.to_dict(), status=201)


def list_reporters(request):
    """GET /api/reporters/"""
    # safe=False is needed because we return a list, not a dict
    return JsonResponse(read_data(REPORTERS_FILE), safe=False, status=200)


def get_reporter(request):
    """GET /api/reporters/?id=1"""
    try:
        reporter_id = get_id_param(request)
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)

    for reporter in read_data(REPORTERS_FILE):
        if reporter['id'] == reporter_id:
            return JsonResponse(reporter, status=200)
    return JsonResponse({'error': 'Reporter not found'}, status=404)


# ---------------------------------------------------------------------------
# /api/issues/
# ---------------------------------------------------------------------------

@csrf_exempt
def issues_api(request):
    if request.method == 'POST':
        return create_issue(request)
    if request.method == 'GET':
        if request.GET.get('id') is not None:
            return get_issue(request)
        if request.GET.get('status') is not None:
            return filter_issues_by_status(request)
        return list_issues(request)
    return method_not_allowed()


def create_issue(request):
    """POST /api/issues/"""
    all_issues = read_data(ISSUES_FILE)
    all_reporters = read_data(REPORTERS_FILE)
    try:
        data = read_body(request)
        check_required(data, ['title', 'description', 'status', 'priority', 'reporter_id'])
        fields = {
            'id': assign_id(data, all_issues),
            'title': data['title'],
            'description': data['description'],
            'status': data['status'],
            'priority': data['priority'],
            'reporter_id': data['reporter_id'],
        }

        # Part B: pick the class from the priority (medium and high use Issue)
        if data['priority'] == 'critical':
            issue = CriticalIssue(**fields)
        elif data['priority'] == 'low':
            issue = LowPriorityIssue(**fields)
        else:
            issue = Issue(**fields)

        issue.validate()

        # 1:many - the reporter_id must belong to a reporter that exists
        if not any(reporter['id'] == issue.reporter_id for reporter in all_reporters):
            raise ValueError(f'Reporter with id {issue.reporter_id} does not exist')
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)

    all_issues.append(issue.to_dict())
    write_data(ISSUES_FILE, all_issues)

    response_data = issue.to_dict()
    response_data['message'] = issue.describe()
    return JsonResponse(response_data, status=201)


def list_issues(request):
    """GET /api/issues/"""
    return JsonResponse(read_data(ISSUES_FILE), safe=False, status=200)


def get_issue(request):
    """GET /api/issues/?id=1"""
    try:
        issue_id = get_id_param(request)
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)

    for issue in read_data(ISSUES_FILE):
        if issue['id'] == issue_id:
            return JsonResponse(issue, status=200)
    return JsonResponse({'error': 'Issue not found'}, status=404)


def filter_issues_by_status(request):
    """GET /api/issues/?status=open"""
    wanted_status = request.GET.get('status')
    if wanted_status not in Issue.VALID_STATUSES:
        return JsonResponse(
            {'error': f"Invalid status. Must be one of: {', '.join(Issue.VALID_STATUSES)}"},
            status=400,
        )

    matching = [issue for issue in read_data(ISSUES_FILE) if issue['status'] == wanted_status]
    return JsonResponse(matching, safe=False, status=200)
