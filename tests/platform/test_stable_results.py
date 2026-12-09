"""Contracts for APIs that formerly changed result type with an option."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from tyx.services import compilation
from tyx.platform.dbus_signature import wire_signature
from tyx.core.undo_history import EditBatch, apply_edits, record_edits


@pytest.mark.parametrize('native', [b'page', [b'page'], [b'first', b'second'], []])
def test_raster_output_always_has_a_page_tuple(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
	native: bytes | list[bytes]) -> None:
	def compile_native(*args: object, **kwargs: object) -> bytes | list[bytes]:
		return native
	monkeypatch.setattr('typst.compile', compile_native)
	pages = compilation.compile_pages('Source', tmp_path)
	assert isinstance(pages, tuple)
	assert pages == ((native,) if isinstance(native, bytes) else tuple(native))


def test_pdf_and_undo_recording_have_separate_result_contracts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	def compile_native(*args: object, **kwargs: object) -> bytes:
		assert kwargs['format'] == 'pdf'
		return b'%PDF-test'
	monkeypatch.setattr('typst.compile', compile_native)
	assert compilation.compile_source('Source', tmp_path) == b'%PDF-test'
	for edits in ([], [(1, 2, 'b')], [(1, 2, 'X')]):
		plain = apply_edits('abc', edits)
		recorded, batch = record_edits('abc', edits)
		assert isinstance(plain, str) and plain == recorded
		assert isinstance(batch, EditBatch)
		assert batch.apply(recorded, reverse=True) == 'abc'


def test_wire_metadata_does_not_replace_python_annotations() -> None:
	captured: dict[str, object] = {}
	def native_decorator(function: Callable[..., object]) -> Callable[..., object]:
		captured.update(function.__annotations__)
		return function
	def echo(value: str) -> str:
		return value
	original = echo.__annotations__.copy()
	wrapped = wire_signature(native_decorator, output='s', value='s')(echo)
	assert captured == {'value': 's', 'return': 's'}
	assert echo.__annotations__ == original
	assert wrapped('text') == 'text'


def test_wire_decoration_failure_restores_python_annotations() -> None:
	def native_decorator(function: Callable[..., object]) -> Callable[..., object]:
		raise ValueError('Invalid wire signature')
	def echo(value: str) -> str:
		return value
	original = echo.__annotations__.copy()
	with pytest.raises(ValueError): wire_signature(native_decorator, output='s')(echo)
	assert echo.__annotations__ == original
