from datetime import UTC, datetime
from types import SimpleNamespace
from unittest import TestCase
from zoneinfo import ZoneInfo

from now import choose, reconcile

ZONE = ZoneInfo("UTC")
NOW = datetime(2026, 1, 5, 11, tzinfo=UTC)


def task(key, hour, end=None, priority=0, project="p"):
    return {"id": key, "projectId": project, "priority": priority,
            "startDate": f"2026-01-05T{hour}:00Z",
            "dueDate": f"2026-01-05T{end or hour}:00Z"}


class SelectionTests(TestCase):
    def test_oldest_first_then_priority_then_id(self):
        rows = [task("z", "11:00", priority=5), task("a", "10:00"),
                task("c", "10:00", priority=1), task("b", "10:00", priority=1)]
        self.assertEqual(choose(rows, NOW, ZONE), "b")

    def test_idle_task_and_grace_window(self):
        rows = [task("soon", "11:05"), {"id": "idle"}]
        self.assertEqual(choose(rows, NOW, ZONE), "soon")
        self.assertIsNone(choose(rows, NOW, ZONE, grace=4))
        self.assertEqual(choose(rows, NOW, ZONE, grace=4, idle="idle"), "idle")

    def test_running_event_yields_to_pending_task_then_recovers(self):
        rows = [task("class", "10:00", "12:00", project="events"), task("buy", "11:00")]
        self.assertEqual(choose(rows, NOW, ZONE, ["events"]), "buy")
        self.assertEqual(choose(rows[:1], NOW, ZONE, ["events"]), "class")
        self.assertIsNone(choose(rows[:1], NOW.replace(hour=12), ZONE, ["events"]))

    def test_most_recent_nested_block(self):
        rows = [task("outer", "08:00", "18:00"), task("inner", "10:00", "14:00")]
        self.assertEqual(choose(rows, NOW, ZONE), "inner")
        self.assertEqual(choose(rows, NOW.replace(hour=14), ZONE), "outer")

    def test_all_day_tasks_wait_until_evening_except_events(self):
        rows = [dict(task("today", "00:00"), isAllDay=True)]
        self.assertIsNone(choose(rows, NOW, ZONE))
        self.assertEqual(choose(rows, NOW, ZONE, ["p"]), "today")
        self.assertEqual(choose(rows, NOW.replace(hour=20), ZONE), "today")

    def test_keep_existing_winner_and_remove_duplicates(self):
        rows = [dict(task("a", "09:00"), tags=["now"]), dict(task("b", "11:00"), tags=["now"])]
        self.assertEqual(reconcile(SimpleNamespace(apply=False), rows, "a"), 1)
        self.assertEqual(reconcile(SimpleNamespace(apply=False), rows, None), 2)
