import threading
from typing import Any

class ConfigurationInstance:
    # System-wide configuration instance using a Singleton pattern
    instance: "ConfigurationInstance | None" = None
    instance_lock = threading.Lock()

    def __new__(cls) -> "ConfigurationInstance":
        # Thread lock is only taken on the first creation,
        # if the instance already exists there will be no lock.
        if cls.instance is None:
            with cls.instance_lock:
                if cls.instance is None:
                    new_instance = super().__new__(cls)
                    new_instance.init()
                    cls.instance = new_instance
        return cls.instance

    def init(self) -> None:
        # default configuration settings. Runs exactly once
        self.settings: dict[str, Any] = {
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
            "max_registrations_per_course": 500,
            "max_active_courses_per_learner": 6,
            # Support policy
            "default_sla_hours": 72
        }

        self.settings_lock = threading.Lock()

    def get(self, key: str, default: Any = None):
        with self.settings_lock:
            return self.settings.get(key, default)

    def set(self, key: str, value: Any):
        with self.settings_lock:
            self.settings[key] = value

    def get_settings(self):
        with self.settings_lock:
            return dict(self.settings)

    def get_grade(self, percentage: float):
        for boundary, letter in self.get("grade_boundaries"):
            if percentage >= boundary:
                return letter
        return "F"

    def is_passing(self, percentage: float):
        return percentage >= self.get("pass_mark")


#### DEBATE HAVING THIS ####
    def reset(cls):
        # Discard the singleton instance
        with cls.instance_lock:
            cls.instance = None

    def __repr__(self):
        return f"ConfigurationInstance(app_name={self.get('app_name')!r}, singleton=True)"