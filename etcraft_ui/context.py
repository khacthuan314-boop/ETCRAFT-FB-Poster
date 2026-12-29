"""Shared runtime context passed to every page in the new UI."""
from dataclasses import dataclass
from typing import Callable

from etcraft_poster.config import AppConfig
from etcraft_poster.core.engine import PostEngine
from etcraft_poster.core.scheduler import ScheduleService
from etcraft_poster.db import Database


@dataclass
class AppContext:
    cfg: AppConfig
    db: Database
    engine: PostEngine
    scheduler: ScheduleService
    notify: Callable[[str, str], None]
    save_config: Callable[[], None]
    on_config_changed: Callable[[], None]
    open_schedule_drawer: Callable[[], None]
    navigate: Callable[[int], None]
