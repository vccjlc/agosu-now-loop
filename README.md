# aGosu Now loop

Open the same TickTick filter on any device and see a single task to tackle next. When you finish it, the loop moves the `now` tag to the next task. That saves a trip back to the full list and another decision.

## Setup

Use Python 3.11 or newer. If your system lacks IANA time zones, run `python -m pip install tzdata`. Get a [TickTick Open API OAuth token](https://developer.ticktick.com/docs#/openapi) with `tasks:read` and `tasks:write`. Set `TICKTICK_ACCESS_TOKEN` in your environment. Keep the token out of files and command history.

```sh
python -m unittest
python now.py --list-projects
python now.py --project LIST_ID --zone Europe/London
```

Replace the example list ID and zone with your own. Repeat `--project` for each list you want to manage. The tests use fixtures and need no token. The preview reads TickTick and prints counts. Add `--apply` to enable writes. Start with a test list and use one instance at a time.

## Keep the filter current

Create a TickTick filter for open tasks tagged `now`. The script runs once by default. To poll once per minute with a calendar list as well as a task list, use your own IDs in this example.

```sh
python now.py --project TASKS --project CALENDAR --events CALENDAR --zone Europe/London --interval 60 --apply
```

1. The oldest task whose start is within five minutes or has passed wins. Ties go by higher priority and then task ID. Use `--grace 0` to wait until the start.
2. If no task is pending, show the most recently started active event. Events are timed blocks in a list marked `--events`, blocks longer than three hours, or multi-day items. When a shorter event ends, a longer one can return.
3. If nothing is due, the filter empties. Supply `--idle-task TASK_ID` to show a dedicated fallback card instead.

A date-only task becomes eligible at 20:00 local time, subject to the same grace period. A date-only event occupies its calendar day. The loop manages the `now` tag only on open tasks in the selected lists. It preserves unrelated tags. Hand-offs take two writes, so a failed run can briefly leave two selections. The next run reconciles them.
