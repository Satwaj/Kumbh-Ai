from datetime import UTC, datetime


def now() -> datetime:
    """The current time in UTC. Tests replace the time by passing their own."""
    return datetime.now(UTC)
