"""Adapter Pattern (Structural) for pluggable notification providers.

- NotificationProvider is the Target interface expected by NotificationService.
- ConsoleNotifier is the Adaptee simulating an external/console output system
  with a different method signature (display_message).
- ConsoleNotificationAdapter adapts ConsoleNotifier to NotificationProvider.

Any other provider (e.g., EmailNotificationAdapter or SMSNotificationAdapter)
can implement NotificationProvider and be swapped in without modifying
NotificationService or RequestService.
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import Optional, TextIO


class NotificationProvider(ABC):
    """Target interface used by NotificationService to deliver notifications."""

    @abstractmethod
    def send(self, recipient: str, subject: str, message: str) -> bool:
        """Deliver a notification to a recipient. Returns True on success."""


class ConsoleNotifier:
    """Adaptee representing a low-level console notification writer."""

    def __init__(self, stream: Optional[TextIO] = None) -> None:
        self._stream = stream

    def display_message(self, banner: str, body: str) -> None:
        """Write a formatted notification block to the configured output stream."""
        target = self._stream if self._stream is not None else sys.stdout
        target.write(f"\n{'=' * 60}\n{banner}\n{'-' * 60}\n{body}\n{'=' * 60}\n")
        target.flush()


class ConsoleNotificationAdapter(NotificationProvider):
    """Adapter that exposes ConsoleNotifier through the NotificationProvider interface."""

    def __init__(self, console_notifier: Optional[ConsoleNotifier] = None) -> None:
        self._console_notifier = console_notifier or ConsoleNotifier()

    def send(self, recipient: str, subject: str, message: str) -> bool:
        """Translate a NotificationProvider.send call into ConsoleNotifier.display_message."""
        banner = f"[NOTIFICATION] {subject}"
        body = f"To: {recipient}\nMessage: {message}"
        self._console_notifier.display_message(banner=banner, body=body)
        return True
