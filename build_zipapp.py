"""Build an executable Python ZIP with the application package at its root."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import pathlib


import argparse
from pathlib import Path
import zipapp

from tyx import __version__


def include(path: Path) -> bool:
	"""Keep distributable source/assets and exclude generated or private files.

	Parameters
	----------
	path : pathlib.Path
		Candidate path relative to the source root during archive creation.

	Returns
	-------
	bool
		Whether the source entry belongs in the distributable archive.
	"""
	if any(part.startswith(".") or part in ("__pycache__", "build", "dist", "venv") or part.endswith(".egg-info") for part in path.parts):
		return False
	return path.name == "py.typed" or path.suffix in ("", ".py", ".md", ".typ", ".typz", ".toml", ".png", ".json")


def build(destination: pathlib.Path) -> pathlib.Path:
	"""Build an executable ZIP from the distributable application files.

	Parameters
	----------
	destination : pathlib.Path
		Destination used by this operation.

	Returns
	-------
	pathlib.Path
		Resolved filesystem location produced by the operation.
	"""
	root = Path(__file__).resolve().parent
	destination = Path(destination).resolve()
	if destination.is_relative_to(root):
		raise ValueError("Write the archive outside the source directory.")
	zipapp.create_archive(root, target=destination, interpreter="/usr/bin/env python3", filter=include, compressed=True)
	return destination


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("output", nargs="?", default=str(Path(__file__).resolve().parent.parent / f"TyX-{__version__}.pyz"))
	print(build(parser.parse_args().output))
