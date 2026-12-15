"""Pick one open task for a TickTick filter and move the now tag with it."""

from datetime import UTC, datetime, timedelta
from time import sleep

from ticktick import local, main, schedule, set_tag


def choose(tasks, now, zone, events=(), grace=5, idle=None):
    """Pending to-dos come first, then running events, then an optional idle card."""
    cutoff = now + timedelta(minutes=grace)
    todos, blocks = [], []
    fallback = None
    for row in tasks:
        key = row["id"]
        if key == idle:
            fallback = key
            continue
        slot = schedule(row, zone)
        if not slot:
            continue
        start, end, days = slot
        if days:
            first, last = days
            start = local(first, 0, zone)
            end = local(last + timedelta(days=1), 0, zone)
        long = days[0] != days[1] if days else end - start > timedelta(hours=3)
        block = end > start and (row["projectId"] in events or long)
        priority = -(row.get("priority") or 0)
        if block:
            if start <= cutoff and now < end:
                blocks.append((-start.timestamp(), end, priority, key))
        else:
            when = local(days[0], 20, zone) if days else start
            if when <= cutoff:
                todos.append((when, priority, key))
    if todos:
        return min(todos)[-1]
    if blocks:
        return min(blocks)[-1]
    return fallback


def unchanged(before, after):
    return all(before.get(k) == after.get(k) for k in (
        "startDate", "dueDate", "timeZone", "isAllDay", "priority",
    ))


def reconcile(client, tasks, winner):
    # Confirm the new selection first. An interrupted handoff can be repaired on the next pass.
    changes = 0
    for row in sorted(tasks, key=lambda t: t["id"] != winner):
        changes += set_tag(client, row, "now", row["id"] == winner,
                           lambda fresh: unchanged(row, fresh))
    return changes


def configure(parser):
    parser.add_argument("--events", action="append", default=[], help="selected list for events")
    parser.add_argument("--grace", type=int, default=5, help="minutes before start, default 5")
    parser.add_argument("--idle-task", help="optional fallback task ID in a selected list")
    parser.add_argument("--interval", type=int, help="seconds between runs, minimum 30")


def run(client, args):
    if not set(args.events) <= set(args.project):
        raise RuntimeError("Each --events ID must also appear as a --project")
    if args.grace < 0 or (args.interval is not None and args.interval < 30):
        raise RuntimeError("Use a nonnegative grace period and an interval of at least 30 seconds")
    while True:
        rows = client.tasks(args.project)
        winner = choose(rows, datetime.now(UTC), args.zone, args.events, args.grace, args.idle_task)
        changed = reconcile(client, rows, winner)
        print("Applied" if client.apply else "Preview",
              f"· selected {int(winner is not None)} · {changed} tag changes", flush=True)
        if not args.interval:
            return
        sleep(args.interval)


if __name__ == "__main__":
    try:
        main(__doc__, configure, run)
    except KeyboardInterrupt:
        pass
