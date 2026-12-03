import logging
from typing import override

import structlog
from rich.console import Console
from rich.text import Text
from structlog.contextvars import bind_contextvars, clear_contextvars, merge_contextvars
from structlog.dev import ConsoleRenderer
from structlog.stdlib import BoundLogger
from structlog.typing import EventDict, WrappedLogger

from app.core.settings import app_settings


def log_color_style(level: str):
    match level:
        case "DEBUG":
            return "bright_black"
        case "INFO":
            return "green"
        case "WARNING":
            return "yellow"
        case "ERROR":
            return "red"
        case "CRITICAL":
            return "bright_red"
        case _:
            return "white"


console = Console()


class RichConsoleRenderer(ConsoleRenderer):
    def __init__(self):
        super().__init__(sort_keys=False)

    _KEY_ORDER: list[str] = [
        "timestamp",
        "level",
        "event",
        "request_id",
        "method",
        "url",
        "query",
        "status_code",
        "function",
        "line",
    ]

    @override
    def __call__(
        self, _logger: WrappedLogger, _method_name: str, event_dict: EventDict
    ) -> str:
        ordered = {k: event_dict[k] for k in self._KEY_ORDER if k in event_dict}
        ordered |= {k: v for k, v in event_dict.items() if k not in ordered}

        level = ordered.get("level", "").upper()
        text = Text()
        text.append(f"{ordered.get('timestamp', '')} ", style="bright_black")
        text.append(f"[{level:<5}] ", style=f"bold {log_color_style(level)}")
        text.append(f"{ordered.get('event', '')}  ", style="green")

        for i, (key, value) in enumerate(ordered.items()):
            if value is None or i < 3:
                continue
            text.append(f"{key}=", style="yellow")
            text.append(f"{value} ", style="cyan")

        console.print(text)
        return ""


def configure_logging():
    logging.basicConfig(level=logging.DEBUG, format="%(message)s")

    processors = [
        merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="%H:%M:%S"),
    ]

    if app_settings.environment == "prod":
        processors = processors + [
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors = processors + [
            RichConsoleRenderer(),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.DEBUG if app_settings.environment == "dev" else logging.INFO
        ),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> BoundLogger:
    return structlog.get_logger(name)


def set_request_context(**kwargs) -> None:
    clear_contextvars()
    bind_contextvars(**kwargs)
