"""
OOP classes for DevTrack.

These are plain Python classes, not Django database models (models.Model).
Data is stored in reporters.json and issues.json, not in a database.
"""
from abc import ABC, abstractmethod
from datetime import datetime


# ---------------------------------------------------------------------------
# Part A - BaseEntity, validate() and to_dict()
# ---------------------------------------------------------------------------

class BaseEntity(ABC):
    """Parent of every entity. It cannot be created directly."""

    @abstractmethod
    def validate(self):
        """Every child class must check its own data and raise ValueError if bad."""
        pass

    def to_dict(self):
        """Turn the object's instance attributes into a dict, ready for JSON."""
        return {
            key: value
            for key, value in self.__dict__.items()
        }


class Reporter(BaseEntity):
    """A person who files issues."""

    def __init__(self, id, name, email, team):
        self.id = id
        self.name = name
        self.email = email
        self.team = team

    def validate(self):
        if not self.name:
            raise ValueError('Name cannot be empty')
        if not isinstance(self.email, str) or '@' not in self.email:
            raise ValueError('Invalid email')
        if not self.team:
            raise ValueError('Team cannot be empty')


class Issue(BaseEntity):
    """A bug report or task filed by a Reporter."""

    # Class attributes: shared by every Issue, so they are NOT in self.__dict__
    # and do not show up in to_dict().
    VALID_STATUSES = ['open', 'in_progress', 'resolved', 'closed']
    VALID_PRIORITIES = ['low', 'medium', 'high', 'critical']

    def __init__(self, id, title, description, status, priority, reporter_id):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id  # 1:many - the Issue points to its Reporter
        self.created_at = str(datetime.now())

    def validate(self):
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError('Title cannot be empty')
        if self.status not in self.VALID_STATUSES:
            raise ValueError(
                f"Invalid status. Must be one of: {', '.join(self.VALID_STATUSES)}"
            )
        if self.priority not in self.VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority. Must be one of: {', '.join(self.VALID_PRIORITIES)}"
            )
        if type(self.reporter_id) is not int:
            raise ValueError('reporter_id must be an integer')

    def describe(self):
        return f"{self.title} [{self.priority}]"


# ---------------------------------------------------------------------------
# Part B - Priority subclasses (method overriding)
# ---------------------------------------------------------------------------

class CriticalIssue(Issue):
    def describe(self):
        return f"[URGENT] {self.title} — needs immediate attention"


class LowPriorityIssue(Issue):
    def describe(self):
        return f"{self.title} — low priority, handle when free"
