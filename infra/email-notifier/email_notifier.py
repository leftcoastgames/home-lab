#!/usr/bin/env python3
"""email_notifier.py — watch a Maildir, push new-mail notes to ntfy.
Produces: ntfy pushes, a CSV notification log, and state.json tracking processed messages.
Consumes: a read-only Dovecot Maildir and data/config.json (the one secret this tool holds).
"""

from __future__ import annotations

import argparse
import csv
import email
import email.policy
import json
import logging
import os
import signal
import sys
import time
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser

try:  # requests is optional; console mode works without it
    import requests
except ImportError:
    requests = None

# settings

DEFAULTS = {
    "maildir": "/maildata",        # INBOX root folder
    "poll_interval": 60,           # seconds between polls
    "bootstrap": False,            # first run absorbs existing mail silently
    "ntfy_url": "https://ntfy.sh",
    "ntfy_topic": "",              # topic name; required for real pushes
    "ntfy_tags": ["incoming_envelope"],
    "click_url": "",               # optional link opened from the notification
    "preview_length": 180,         # body characters shown in the push
    "ignore_senders": [],          # senders to track without notifying
    "data_dir": "",                # defaults to the folder holding config.json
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
    return config


# file helpers

def load_state(path: str) -> set[str]:
    """Load processed message filenames from state.json."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return set(json.load(fh).get("known", []))
    except (FileNotFoundError, json.JSONDecodeError, AttributeError):
        return set()


def save_state(path: str, seen: set[str]) -> None:
    """Save the seen set to state.json."""
    payload = {"known": sorted(seen)[-5000:]}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    os.replace(tmp, path)  # atomic replace


def append_csv(path: str, notification: dict) -> None:
    """Append one notification row to notifications.csv."""
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if new_file:
            writer.writerow(["timestamp", "filename", "sender", "subject",
                             "preview", "attachment"])
        writer.writerow([
            time.strftime("%Y-%m-%d %H:%M:%S"),
            notification["filename"],
            notification["sender"],
            notification["subject"],
            notification["preview"],
            notification["attachment"],
        ])


def setup_logging(log_path: str) -> None:
    """Log to stdout and to monitor.log."""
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


# email parsing

class HTMLStripper(HTMLParser):
    """Strip tags out of an HTML email body."""

    BREAK_TAGS = {"br", "p", "div", "tr", "li", "h1", "h2", "h3"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Append a newline when the tag is a line breaker."""
        if tag in self.BREAK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        """Append raw text data to the parts list."""
        self.parts.append(data)

    def text(self) -> str:
        """The stripped text — the accumulated parts joined."""
        return "".join(self.parts)


def html_to_text(html: str) -> str:
    """Return plain text for an HTML string."""
    stripper = HTMLStripper()
    stripper.feed(html)
    return stripper.text()


def _safe_content(part) -> str:
    """Return a part's decoded content, or an empty string on failure."""
    try:
        return part.get_content()
    except Exception:
        return ""


def extract_body(msg) -> str:
    """Return the readable body, preferring text/plain over text/html."""
    plain = html = ""
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue
        if part.get_content_disposition() == "attachment":
            continue
        if part.get_content_type() == "text/plain" and not plain:
            plain = _safe_content(part)
        elif part.get_content_type() == "text/html" and not html:
            html = _safe_content(part)
    if plain.strip():
        return plain
    return html_to_text(html) if html else ""


def notification_title(notification: dict) -> str:
    """One-line headline for the push notification."""
    return f"New email from {notification['sender']}"


def notification_body(notification: dict) -> str:
    """Short body for the push notification: subject + body preview."""
    lines = [notification["subject"]]
    if notification["preview"]:
        lines.append(notification["preview"])
    if notification["attachment"]:
        lines.append("[has attachment]")
    return "\n".join(lines)


def has_attachment(msg) -> bool:
    """True if any MIME part is a real attachment."""
    return any(part.get_content_disposition() == "attachment" for part in msg.walk())


def build_notification(path: str, preview_length: int) -> dict:
    """Parse one message file into a small dict describing the notification."""
    with open(path, "rb") as fh:
        msg = email.message_from_binary_file(fh, policy=email.policy.default)

    name, addr = parseaddr(str(msg.get("From", "")))
    subject = str(msg.get("Subject", "")).strip() or "(no subject)"

    when = "(unknown time)"
    date_header = msg.get("Date")
    if date_header:
        try:
            when = parsedate_to_datetime(str(date_header)).strftime("%Y-%m-%d %H:%M")
        except (TypeError, ValueError):
            pass

    body = " ".join(extract_body(msg).split())  # collapse all whitespace
    preview = body[:preview_length]
    if len(body) > preview_length:
        preview += "..."

    return {
        "filename": os.path.basename(path),
        "address": addr or "unknown",
        "sender": name.strip() or addr or "unknown sender",
        "subject": subject,
        "preview": preview,
        "attachment": has_attachment(msg),
        "date": when,
    }


# channels

class NotificationChannel:
    """Base class for a delivery channel."""

    name = "channel"

    def send(self, notification: dict) -> None:
        """Deliver one notification, or raise on failure."""
        raise NotImplementedError


class ConsoleChannel(NotificationChannel):
    """Print notifications instead of pushing."""

    name = "console"

    def send(self, notification: dict) -> None:
        """Print the notification to the console."""
        print("=" * 62)
        print(notification_title(notification))
        print(notification_body(notification))
        print("=" * 62)


class NtfyChannel(NotificationChannel):
    """Push notifications to a phone through the ntfy.sh REST API."""

    name = "ntfy"

    def __init__(self, url: str, topic: str, tags=None, click: str = ""):
        self.url = url.rstrip("/")
        self.topic = topic
        self.tags = tags or []
        self.click = click

    def send(self, notification: dict) -> None:
        """POST the notification to the ntfy topic — the phone push."""
        if requests is None:
            raise RuntimeError("the `requests` package is not installed")
        if not self.topic:
            raise RuntimeError("ntfy_topic is not set in config.json")
        payload = {
            "topic": self.topic,
            "title": notification_title(notification),
            "message": notification_body(notification),
            "tags": self.tags,
        }
        if self.click:
            payload["click"] = self.click
        response = requests.post(self.url, json=payload, timeout=15)
        response.raise_for_status()  # a failed push raises and retries on the next poll


# watcher

class EmailWatcher:
    """Scan a Maildir and push notifications for new messages."""

    def __init__(self, config: dict, state_path: str, csv_path: str,
                 channels: list[NotificationChannel]):
        self.maildir = config["maildir"]
        self.interval = int(config["poll_interval"])
        self.preview_length = int(config["preview_length"])
        self.ignore = [s.lower() for s in config["ignore_senders"] if s]
        self.channels = channels
        self.state_path = state_path
        self.csv_path = csv_path
        self.seen = load_state(state_path)

    def scan_maildir(self) -> list[tuple[str, str]]:
        """Return (uid, path) pairs for every unprocessed message file."""
        found = []
        for subfolder in ("new", "cur"):
            folder = os.path.join(self.maildir, subfolder)
            if not os.path.isdir(folder):
                continue
            for filename in os.listdir(folder):
                uid = filename.split(":2,")[0]
                if uid in self.seen:
                    continue
                path = os.path.join(folder, filename)
                if os.path.isfile(path):
                    found.append((uid, path))
        found.sort(key=lambda item: item[1])  # oldest first
        return found

    def mark_seen(self, uid: str) -> None:
        """Record the uid as seen and persist the state file."""
        self.seen.add(uid)
        save_state(self.state_path, self.seen)

    def is_ignored(self, notification: dict) -> bool:
        """True if the sender matches ignore_senders."""
        sender = notification["sender"].lower()
        address = notification["address"].lower()
        return any(s in sender or s in address for s in self.ignore)

    def process_message(self, uid: str, path: str) -> bool:
        """Filter and push one message; return True when fully handled."""
        try:
            notification = build_notification(path, self.preview_length)
        except Exception:
            logging.warning("could not parse %s -- marking as seen anyway", path)
            self.mark_seen(uid)  # bad files get marked seen, not retried forever
            return False

        if self.is_ignored(notification):
            logging.info("skipped %s (ignored sender: %s)", uid, notification["address"])
            self.mark_seen(uid)
            return False

        for channel in self.channels:
            try:
                channel.send(notification)
            except Exception as exc:
                logging.error("%s channel failed for %s: %s", channel.name, uid, exc)
                return False  # stays unseen, retried on the next poll

        append_csv(self.csv_path, notification)
        self.mark_seen(uid)
        logging.info('pushed "%s" from %s', notification["subject"], notification["sender"])
        return True

    def poll_once(self) -> int:
        """Scan once; return how many notifications were sent."""
        delivered = 0
        for uid, path in self.scan_maildir():
            if self.process_message(uid, path):
                delivered += 1
        return delivered

    def bootstrap(self) -> int:
        """Record existing messages without notifying."""
        existing = self.scan_maildir()
        for uid, _path in existing:
            self.mark_seen(uid)
        logging.info("bootstrap: recorded %d existing message(s)", len(existing))
        return len(existing)

    def run(self) -> None:
        """Poll forever until stopped."""
        logging.info("watching %s (new + cur) every %ds", self.maildir, self.interval)
        while True:
            try:
                delivered = self.poll_once()
                if delivered:
                    logging.info("sent %d notification(s)", delivered)
            except Exception:
                logging.exception("poll failed -- retrying next cycle")
            time.sleep(self.interval)


# cli

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line flags."""
    parser = argparse.ArgumentParser(
        description="Watch a Maildir and push new-email notifications via ntfy.sh."
    )
    parser.add_argument("--config",
                        default=os.environ.get("EMAIL_NOTIFIER_CONFIG", "config.json"),
                        help="path to config.json (default: %(default)s)")
    parser.add_argument("--maildir", help="override the maildir path from config.json")
    parser.add_argument("--interval", type=int,
                        help="override the poll interval (seconds)")
    parser.add_argument("--once", action="store_true", help="poll one time and exit")
    parser.add_argument("--console", action="store_true",
                        help="print notifications instead of POSTing to ntfy (offline)")
    parser.add_argument("--test", action="store_true",
                        help="send one test notification and exit")
    parser.add_argument("--bootstrap", action="store_true",
                        help="first run: record existing mail silently, notify nothing")
    return parser.parse_args(argv)


def build_channels(config: dict, console_only: bool) -> list[NotificationChannel]:
    """Build the channel list for this run."""
    channels: list[NotificationChannel] = [ConsoleChannel()]
    if not console_only:
        channels.append(NtfyChannel(config["ntfy_url"], config["ntfy_topic"],
                                    config["ntfy_tags"], config["click_url"]))
    return channels


def main(argv=None) -> None:
    """The entry: parse args, load the config, and run the poll loop."""
    args = parse_args(argv)
    config = load_config(args.config)  # exits if the file is missing or invalid

    if args.maildir:
        config["maildir"] = args.maildir
    if args.interval:
        config["poll_interval"] = args.interval

    # state and log files live next to config.json by default
    data_dir = config.get("data_dir") or os.path.dirname(os.path.abspath(args.config))
    state_path = os.path.join(data_dir, "state.json")
    csv_path = os.path.join(data_dir, "notifications.csv")
    setup_logging(os.path.join(data_dir, "monitor.log"))

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # exit cleanly on docker stop

    watcher = EmailWatcher(config, state_path, csv_path,
                           build_channels(config, console_only=args.console))

    if (args.bootstrap or config["bootstrap"]) and not os.path.exists(state_path):
        watcher.bootstrap()

    if args.test:
        test = {"filename": "", "address": "", "sender": "email-notifier",
                "subject": "Test notification",
                "preview": "If this shows up, the email notifier is working.",
                "attachment": False, "date": time.strftime("%Y-%m-%d %H:%M")}
        for channel in watcher.channels:
            channel.send(test)
        print("test notification sent")
        return

    if args.once:
        delivered = watcher.poll_once()
        print(f"poll complete: {delivered} notification(s) sent")
        return

    watcher.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nstopped")
