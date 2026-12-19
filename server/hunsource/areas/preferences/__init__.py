"""Preferences: what each user wants to see in the stream list, and in which order."""

from hunsource.areas.preferences._arrange import arrange, best_few
from hunsource.areas.preferences._model import Criterion, Preferences
from hunsource.areas.preferences._service import PreferenceStore

__all__ = ["Criterion", "PreferenceStore", "Preferences", "arrange", "best_few"]
