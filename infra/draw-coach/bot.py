#!/usr/bin/env python3
# bot.py — the draw-coach: one drawing assignment a day, pushed at ping time.
"""bot.py — the draw-coach: one drawing assignment a day, pushed at ping time.
Produces: ntfy pushes (warmup + main drawabox work + a 50% rule prompt),
state.json progress, and coach.csv / coach.log records.
Consumes: curriculum.json and prompts.json (the plan) plus data/config.json
(the one secret this tool holds — the ntfy topic).
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import random
import signal
import sys
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

try:  # requests is optional; console mode works without it
    import requests
except ImportError:
    requests = None

# settings

DEFAULTS = {
    "ntfy_url": "https://ntfy.sh",
    "ntfy_topic": "",             # topic name; required for real pushes
    "ping_time": "19:00",         # when the daily push fires (config timezone)
    "timezone": "America/Los_Angeles",
    "pages_per_day": 2,           # lesson pages per session
    "boxes_per_day": 8,           # 250 box challenge pace
    "cylinders_per_day": 8,       # 250 cylinder challenge pace
    "chests_per_day": 4,          # 100 treasure chest pace (kept mixed)
    "wheels_per_day": 2,          # 25 wheel challenge pace
    "healthchecks_url": "",       # optional dead-man switch pinged after each push
    "data_dir": "",               # defaults to the folder holding config.json
}

# challenge unit id -> config key that carries its per-day pace
PACE_KEYS = {
    "250-boxes": "boxes_per_day",
    "250-cylinders": "cylinders_per_day",
    "100-chests": "chests_per_day",
    "25-wheels": "wheels_per_day",
}


def load_config(path: str) -> dict:
    """Load config.json and merge it over the defaults."""
    config = dict(DEFAULTS)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            loaded = json.load(fh)
    except FileNotFoundError:
        raise SystemExit(f"config file not found: {path} (copy config.example.json)")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path} is not valid JSON: {exc}")
    if not isinstance(loaded, dict):
        raise SystemExit(f"{path} must contain a JSON object")
    unknown = set(loaded) - set(DEFAULTS)
    if unknown:
        logging.warning("ignoring unknown config keys: %s", ", ".join(sorted(unknown)))
    config.update(loaded)
    try:
        datetime.strptime(config["ping_time"], "%H:%M")
    except ValueError:
        raise SystemExit(f"{path}: ping_time must be HH:MM (24h), got {config['ping_time']!r}")
    return config


def load_json(path: str, what: str) -> dict:
    """Load one of the plan files (curriculum or prompts)."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise SystemExit(f"{what} not found at {path} - it ships with the stack")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path} is not valid JSON: {exc}")


# the plan

def build_days(curriculum: dict, config: dict) -> list[dict]:
    """Expand the curriculum into the full ordered list of daily assignments."""
    days: list[dict] = []
    for unit in curriculum["units"]:
        kind = unit["kind"]
        if kind == "reading":
            days.append({"unit": unit, "main": unit["brief"], "noun": "reading"})
        elif kind == "lesson":
            per_day = int(config["pages_per_day"])
            for exercise in unit["exercises"]:
                total = int(exercise["pages"])
                start = 1
                while start <= total:
                    end = min(start + per_day - 1, total)
                    span = f"page {start}" if start == end else f"pages {start}-{end}"
                    span += f" of {total} - {exercise['name']}"
                    days.append({"unit": unit, "main": span,
                                 "tip": exercise.get("tip", ""), "noun": exercise["name"]})
                    start = end + 1
        elif kind == "challenge":
            per_day = int(config[PACE_KEYS[unit["id"]]])
            noun = unit.get("noun", unit["id"])
            for phase in unit["phases"]:
                total = int(phase["count"])
                start = 1
                while start <= total:
                    end = min(start + per_day - 1, total)
                    span = f"{noun} {start}-{end} of {total}"
                    if len(unit["phases"]) > 1:
                        span += f" ({phase['name']})"
                    days.append({"unit": unit, "main": span,
                                 "tip": phase.get("tip", ""), "noun": noun})
                    start = end + 1
        else:
            raise SystemExit(f"curriculum unit {unit.get('id')!r} has unknown kind {kind!r}")
    return days


def day_summary(day: dict) -> str:
    """One-line summary of a day's assignment (CSV + titles)."""
    return f"{day['unit']['title']}: {day['main']}"


def warmup_pool(days: list[dict], done_count: int) -> list[str]:
    """Warmups draw from every exercise finished so far (the completed days)."""
    pool: list[str] = []
    for day in days[:done_count]:
        name = day["noun"]
        if name != "reading" and name not in pool:
            pool.append(name)
    return pool


# state

def default_state(today: date) -> dict:
    """The fresh state: day 1, no streak, nothing logged."""
    return {"started": today.isoformat(), "current_day": 1,
            "streak": 0, "best_streak": 0, "last_done": "", "last_push": "",
            "assigned_on": "", "log": []}


def load_state(path: str, today: date) -> dict:
    """Load state.json, or seed a fresh one on the very first run."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            state = json.load(fh)
        if not isinstance(state, dict) or "current_day" not in state:
            raise ValueError("state.json is missing current_day")
        return state
    except FileNotFoundError:
        return default_state(today)
    except (json.JSONDecodeError, ValueError) as exc:
        raise SystemExit(f"{path} is not usable state: {exc} (fix or delete it)")


def save_state(path: str, state: dict) -> None:
    """Persist state atomically (tmp file + rename)."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1)
    os.replace(tmp, path)  # atomic replace


def append_csv(path: str, kind: str, day_number: int, summary: str) -> None:
    """Append one row to the permanent coach.csv log."""
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if new_file:
            writer.writerow(["timestamp", "kind", "day", "assignment"])
        writer.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), kind, day_number, summary])


# channels

class ConsoleChannel:
    """Print the push instead of POSTing it (offline mode)."""

    name = "console"

    def send(self, title: str, body: str, click: str, tags: list) -> None:
        """Print one push-shaped block to stdout."""
        print("=" * 62)
        print(title)
        print("-" * 62)
        print(body)
        if click:
            print(f"click: {click}")
        print("=" * 62)


class NtfyChannel:
    """Push notifications to a phone through the ntfy.sh REST API."""

    name = "ntfy"

    def __init__(self, url: str, topic: str, tags: list):
        self.url = url.rstrip("/")
        self.topic = topic
        self.tags = tags

    def send(self, title: str, body: str, click: str, tags: list) -> None:
        """POST one push to the topic - the phone ping."""
        if requests is None:
            raise RuntimeError("the `requests` package is not installed")
        if not self.topic:
            raise RuntimeError("ntfy_topic is not set in data/config.json")
        payload = {"topic": self.topic, "title": title, "message": body,
                   "tags": tags or ["art"]}
        if click:
            payload["click"] = click
        response = requests.post(self.url, json=payload, timeout=15)
        response.raise_for_status()  # a failed push raises; the loop retries


def healthcheck_ping(url: str) -> None:
    """Ping the healthchecks.io dead-man switch (silence is itself an alert)."""
    if not url:
        return
    if requests is None:
        logging.warning("healthchecks_url set but `requests` is not installed")
        return
    try:
        requests.get(url, timeout=10)
    except Exception as exc:
        logging.warning("healthchecks ping failed: %s", exc)


# assignments

def build_assignment(state: dict, days: list[dict], prompts: dict,
                     today: date, overdue: bool) -> dict:
    """Compose today's push: title, body, click url."""
    number = int(state["current_day"])
    if number < 1 or number > len(days):
        raise SystemExit(f"state.current_day {number} is outside the curriculum "
                         f"(1-{len(days)}); fix or delete state.json")
    day = days[number - 1]
    unit = day["unit"]
    total = len(days)

    rng = random.Random(f"{today.isoformat()}|{number}")
    pool = warmup_pool(days, number - 1)
    if pool:
        warmup = rng.choice(pool)
        warmup_line = f"Warmup (10-15 min): {warmup} - one small sheet, no pressure"
    else:
        warmup_line = "Warmup: none yet - Lesson 0 reading is today's whole task"

    prompt_list = prompts.get("prompts", [])
    if prompt_list:
        pick = rng.choice(prompt_list)
        prompt_line = f"50% rule ({pick.get('tag', 'fun')}): {pick['text']}"
    else:
        prompt_line = "50% rule: draw something fun, from life or reference"

    closers = prompts.get("closers", [])
    closer = rng.choice(closers) if closers else "Pens up."

    title = f"Draw Coach day {number}/{total}: {unit['title']}"
    lines = [warmup_line, f"Main: {day['main']}"]
    if day.get("tip"):
        lines.append(f"Note: {day['tip']}")
    lines += [prompt_line,
              f"Lesson page: {unit['url']}",
              f"Streak {state.get('streak', 0)} (best {state.get('best_streak', 0)}). "
              f"{closer}"]
    if overdue:
        lines.insert(0, f"Still open from {state.get('assigned_on', 'earlier')} - "
                        "today is a good drawing day.")
    return {"title": title, "body": "\n".join(lines), "click": unit["url"]}


def mark_done(state: dict, days: list[dict], today: date, path: str) -> str:
    """Log the current day as done, advance, update the streak."""
    number = int(state["current_day"])
    day = days[number - 1]
    yesterday = (today - timedelta(days=1)).isoformat()
    if state.get("last_done") == yesterday:
        state["streak"] = int(state.get("streak", 0)) + 1
    else:
        state["streak"] = 1
    state["best_streak"] = max(int(state.get("best_streak", 0)), state["streak"])
    state["last_done"] = today.isoformat()
    state["log"] = state.get("log", [])[-2000:] + [
        {"date": today.isoformat(), "status": "done", "day": number,
         "assignment": day_summary(day)}]
    if number < len(days):
        state["current_day"] = number + 1
        state["assigned_on"] = today.isoformat()
        state["last_push"] = ""  # the new day earns its own push
    else:
        state["assigned_on"] = ""  # curriculum complete; status says so
    save_state(path, state)
    return day_summary(day)


def mark_skip(state: dict, days: list[dict], today: date, path: str) -> str:
    """Log a skipped day and advance without streak credit."""
    number = int(state["current_day"])
    day = days[number - 1]
    state["streak"] = 0
    state["log"] = state.get("log", [])[-2000:] + [
        {"date": today.isoformat(), "status": "skipped", "day": number,
         "assignment": day_summary(day)}]
    if number < len(days):
        state["current_day"] = number + 1
        state["assigned_on"] = today.isoformat()
        state["last_push"] = ""
    save_state(path, state)
    return day_summary(day)


# setup helpers

def setup_logging(log_path: str) -> None:
    """Log to stdout and to coach.log."""
    handlers = [logging.StreamHandler(sys.stdout)]
    try:
        handlers.append(logging.FileHandler(log_path, encoding="utf-8"))
    except OSError:
        pass  # fall back to stdout only
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        description="Daily drawing coach: pushes the day's drawabox assignment "
                    "via ntfy.sh and tracks the streak.")
    parser.add_argument("--config",
                        default=os.environ.get("DRAW_COACH_CONFIG", "/data/config.json"),
                        help="path to config.json (default: %(default)s)")
    parser.add_argument("--console", action="store_true",
                        help="print pushes instead of POSTing to ntfy (offline)")
    parser.add_argument("--today", action="store_true",
                        help="push today's assignment once and exit")
    parser.add_argument("--done", action="store_true",
                        help="mark the current day complete and advance")
    parser.add_argument("--skip", action="store_true",
                        help="mark the current day skipped and advance (streak resets)")
    parser.add_argument("--status", action="store_true",
                        help="print progress without pushing")
    parser.add_argument("--test", action="store_true",
                        help="send one test push and exit")
    return parser.parse_args(argv)


def status_lines(state: dict, days: list[dict], today: date) -> list[str]:
    """The human-readable progress dashboard."""
    number = int(state["current_day"])
    total = len(days)
    log = state.get("log", [])
    done_days = sum(1 for entry in log if entry["status"] == "done")
    skipped = sum(1 for entry in log if entry["status"] == "skipped")
    lines = [f"draw-coach status - {today.isoformat()}",
             f"current: day {number}/{total} - {day_summary(days[number - 1])}",
             f"logged: {done_days} done, {skipped} skipped; "
             f"streak {state.get('streak', 0)} (best {state.get('best_streak', 0)})"]
    upcoming = days[number:number + 2]
    if upcoming:
        lines.append("next up:")
        for entry in upcoming:
            lines.append(f"  - {day_summary(entry)}")
    return lines


def run_daemon(state: dict, days: list[dict], prompts: dict, config: dict,
               channels: list, state_path: str, csv_path: str) -> None:
    """Fire the daily push at ping time, forever."""
    tz = ZoneInfo(config["timezone"])
    ping_hour, ping_minute = (int(part) for part in config["ping_time"].split(":"))
    logging.info("draw-coach running; ping at %s %s (%d days planned)",
                 config["ping_time"], config["timezone"], len(days))
    while True:
        now = datetime.now(tz)
        target = now.replace(hour=ping_hour, minute=ping_minute, second=0, microsecond=0)
        today = now.date()
        if now >= target and state.get("last_push") != today.isoformat():
            number = int(state["current_day"])
            overdue = state.get("assigned_on", "") not in ("", today.isoformat())
            push = build_assignment(state, days, prompts, today, overdue)
            try:
                for channel in channels:
                    channel.send(push["title"], push["body"], push["click"], ["art"])
                state["last_push"] = today.isoformat()
                save_state(state_path, state)
                append_csv(csv_path, "push", number, day_summary(days[number - 1]))
                healthcheck_ping(config["healthchecks_url"])
                logging.info("pushed day %s", number)
            except Exception as exc:
                logging.error("push failed: %s -- retrying next cycle", exc)
        time.sleep(60)


def main(argv=None) -> None:
    """The entry: parse args, load the plan, route to the requested mode."""
    args = parse_args(argv)
    config = load_config(args.config)
    here = config.get("data_dir") or os.path.dirname(os.path.abspath(args.config))
    stack_dir = os.path.dirname(os.path.abspath(__file__))
    curriculum = load_json(os.path.join(stack_dir, "curriculum.json"), "curriculum.json")
    prompts = load_json(os.path.join(stack_dir, "prompts.json"), "prompts.json")
    days = build_days(curriculum, config)
    state_path = os.path.join(here, "state.json")
    csv_path = os.path.join(here, "coach.csv")
    setup_logging(os.path.join(here, "coach.log"))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # exit cleanly on docker stop

    today = datetime.now(ZoneInfo(config["timezone"])).date()
    state = load_state(state_path, today)

    if args.test:
        body = (f"If this shows up, the draw-coach is working. "
                f"{len(days)} days are planned; day {state['current_day']} is current.")
        channels: list = [ConsoleChannel()]
        if not args.console:
            channels.append(NtfyChannel(config["ntfy_url"], config["ntfy_topic"], ["art"]))
        for channel in channels:
            channel.send("Draw Coach test", body, "", ["art"])
        print("test push sent")
        return

    if args.status:
        print("\n".join(status_lines(state, days, today)))
        return

    if args.done:
        summary = mark_done(state, days, today, state_path)
        append_csv(csv_path, "done", state["log"][-1]["day"], summary)
        print(f"done: {summary}")
        print("\n".join(status_lines(state, days, today)))
        return

    if args.skip:
        summary = mark_skip(state, days, today, state_path)
        append_csv(csv_path, "skip", state["log"][-1]["day"], summary)
        print(f"skipped: {summary} (streak reset)")
        return

    if args.today:
        channels = [ConsoleChannel()]
        if not args.console:
            channels.append(NtfyChannel(config["ntfy_url"], config["ntfy_topic"], ["art"]))
        overdue = state.get("assigned_on", "") not in ("", today.isoformat())
        push = build_assignment(state, days, prompts, today, overdue)
        for channel in channels:
            channel.send(push["title"], push["body"], push["click"], ["art"])
        append_csv(csv_path, "push", int(state["current_day"]),
                   day_summary(days[int(state["current_day"]) - 1]))
        return

    run_daemon(state, days, prompts, config,
               [NtfyChannel(config["ntfy_url"], config["ntfy_topic"], ["art"])],
               state_path, csv_path)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nstopped")
