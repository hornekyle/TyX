"""Recent-file preferences and normalization without widget dependencies."""
from __future__ import annotations
import os
from collections.abc import Iterable
from pathlib import Path
DEFAULT_RECENT_FILE_LIMIT = 10
MAX_RECENT_FILE_LIMIT = 100


def validate_recent_file_limit(value: int) -> int:
	"""Validate the configured maximum number of remembered file paths.

	Parameters
	----------
	value : int
		Value to validate, assign or convert.

	Returns
	-------
	int
		Validated values with supported defaults and normalization applied.
	"""
	if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_RECENT_FILE_LIMIT:
		raise ValueError(f'Recent files must be a whole number from 0 to {MAX_RECENT_FILE_LIMIT}.')
	return value

def normalize_recent_files(values: Iterable[str], limit: int) -> list[str]:
	"""Keep ordered, unique absolute paths without probing disks or shares.

	Parameters
	----------
	values : iterable of str
		Stored absolute filenames; invalid and duplicate entries are
		discarded.
	limit : int
		Maximum number of recent-file entries to retain.

	Returns
	-------
	list of str
		Most-recent-first absolute filenames after validation and
		deduplication.
	"""
	if not limit or not isinstance(values, list): return []
	result = []; seen = set()
	for value in values:
		if not isinstance(value, str) or not value or '\x00' in value or not Path(value).is_absolute(): continue
		value = os.path.normpath(value); key = os.path.normcase(value)
		if key in seen: continue
		seen.add(key); result.append(value)
		if len(result) == limit: break
	return result
