from __future__ import annotations 

import threading
from typing import Any

class ConfigurationInstance:
    # System-wide configuration instance using a Singleton pattern
    _instance: "ConfigurationInstance | None" = None
    _instance_lock = threading.Lock()

    def __new__(cls) -> "ConfigurationInstance":
        # Thread lock is only taken on the first creation,
        # if the instance already exists there will be no lock.
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance.init()
                    cls._instance = instance
        return cls._instance

    def init(self) -> None:
        # default configuration settings. Runs exactly once
        self._settings: dict[str, Any] = {
            "app_name": "Training Platform",
            "environment": "beta",
            # Assessment policy
            "pass_mark": 50.0,
            "grade_boundaries": [
                (80.0, "A"),
                (70.0, "B"),
                (60.0, "C"),
                (50.0, "D"),
                (0.0, "F")
            ],
            # Enrolment policy
            "max_registrations_per_course": 25,
            "max_active_courses_per_learner": 6,
            # Support policy
            "default_sla_hours": 72
        }

        self._settings_lock = threading.Lock()

    def get(self, key: str, default: Any = None):
        with self._settings_lock:
            return self._settings.get(key, default)

    def set(self, key: str, value: Any):
        with self._settings_lock:
            self._settings[key] = value

    def get_settings(self):
        with self._settings_lock:
            return dict(self._settings)

    def get_grade(self, percentage: float):
        for boundary, letter in self.get("grade_boundaries"):
            if percentage >= boundary:
                return letter
        return "F"

    def is_passing(self, percentage: float):
        return percentage >= self.get("pass_mark")

    @classmethod
    def reset(cls):
        # Discard the singleton instance
        with cls._instance_lock:
            cls._instance = None

    def __repr__(self):
        return f"ConfigurationInstance(app_name={self.get('app_name')!r}, singleton=True)"