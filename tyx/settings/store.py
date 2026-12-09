"""Atomic preferences storage, independent of schema and widgets."""
from __future__ import annotations

from collections.abc import Mapping
import json
import os
from pathlib import Path
import tempfile
from typing import cast


class SettingsStore:
	def __init__(self, path: Path) -> None:
		"""Initialize the settings store.

		Parameters
		----------
		path : Path
			Filesystem path of the file or directory being processed.
		"""
		self.path = path
		self.suspended=False

	def read(self) -> dict[str, object]:
		"""Read a JSON settings object, falling back to an empty mapping.

		Returns
		-------
		dict[str, object]
			Mapping containing the requested or normalized values.
		"""
		try: data = json.loads(self.path.read_text(encoding='utf-8'))
		except (OSError, ValueError): return {}
		return cast(dict[str, object], data) if isinstance(data, dict) else {}

	def write(self, values: Mapping[str, object]) -> None:
		"""Atomically replace a JSON file unless preference saving is suspended.

		Parameters
		----------
		values : Mapping[str, object]
			Values supplied for validation, lookup or assignment.
		"""
		if self.suspended:return
		self.path.parent.mkdir(parents=True, exist_ok=True)
		fd, temporary = tempfile.mkstemp(dir=self.path.parent, prefix='.preferences-')
		try:
			with os.fdopen(fd, 'w', encoding='utf-8') as stream:
				json.dump(dict(values), stream, indent=2)
				stream.write('\n')
			os.replace(temporary, self.path)
		finally:
			Path(temporary).unlink(missing_ok=True)
