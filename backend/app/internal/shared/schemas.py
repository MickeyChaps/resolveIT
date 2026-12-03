from enum import StrEnum


class Priority(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Status(StrEnum):
    OPEN = "OPEN"
    UNASSIGNED = "UNASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    TESTING = "TESTING"
    RESOLVED = "RESOLVED"
    REOPENED = "REOPENED"


class Category(StrEnum):
    HARDWARE = "HARDWARE"
    NETWORK = "NETWORK"
    CYBER = "CYBER"


class Role(StrEnum):
    JUNIOR_AGENT = "JUNIOR_AGENT"
    SENIOR_AGENT = "SENIOR_AGENT"


class ActivityRange(StrEnum):
    THREE_MONTHS = "3m"
    SIX_MONTHS = "6m"
    TWELVE_MONTHS = "12m"
