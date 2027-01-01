"""Formatting helpers for transit delay messages."""

class DelayFormatter:
    @staticmethod
    def format_delay(corridor: str, minutes_late: int) -> str:
        severity = "MAJOR" if minutes_late >= 15 else "MINOR"
        return f"{severity}: {corridor} delayed {minutes_late}m"
