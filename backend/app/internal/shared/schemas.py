
from enum import Enum


class Priority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Status(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    TESTING = "TESTING"
    COMPLETED = "COMPLETED"
    REOPENED = "REOPENED"

class Category(str, Enum):
    HARDWARE = "HARDWARE"
    NETWORK = "NETWORK"
    CYBER = "CYBER"

class Role(str, Enum):
    JUNIOR_AGENT = "JUNIOR_AGENT"
    SENIOR_AGENT = "SENIOR_AGENT"