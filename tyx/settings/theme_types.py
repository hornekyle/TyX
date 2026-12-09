"""Shared records at the ttk theme and desktop-settings boundaries."""
from __future__ import annotations
from typing import Any, TypedDict


PaletteFingerprint = tuple[
	tuple[tuple[str, int, int], ...],
	tuple[tuple[str, str], ...],
	tuple[str, int] | None,
	str,
]


class PaletteSnapshot(TypedDict):
	colors: dict[str, str]
	font: tuple[str, int] | None
	scheme: str
	fingerprint: PaletteFingerprint
	found: bool


class ThemeElement(TypedDict, total=False):
	# ttk options include Tcl objects, images, fonts and callback registrations.
	configure: dict[str, Any]
	map: dict[str, list[tuple[Any, ...]]]
	layout: list[tuple[str, dict[str, Any]]]


ThemeSettings = dict[str, ThemeElement]
