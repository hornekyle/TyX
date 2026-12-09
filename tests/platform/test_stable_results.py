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
	"""Verify raster output always has a page tuple.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	native : bytes | list[bytes]
		Test case native supplied to this regression check.
	"""
	def compile_native(*args: object, **kwargs: object) -> bytes | list[bytes]:
		"""Compile the native.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		bytes | list[bytes]
			Fixture or simulated result consumed by the test.
		"""
		return native
	monkeypatch.setattr('typst.compile', compile_native)
	pages = compilation.compile_pages('Source', tmp_path)
	assert isinstance(pages, tuple)
	assert pages == ((native,) if isinstance(native, bytes) else tuple(native))


def test_pdf_and_undo_recording_have_separate_result_contracts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	"""Verify PDF and undo recording have separate result contracts.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	def compile_native(*args: object, **kwargs: object) -> bytes:
		"""Compile the native.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		bytes
			Fixture or simulated result consumed by the test.
		"""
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
	"""Verify wire metadata does not replace python annotations."""
	captured: dict[str, object] = {}
	def native_decorator(function: Callable[..., object]) -> Callable[..., object]:
		"""Return the native decorator for the stable results.

		Parameters
		----------
		function : Callable[..., object]
			Callable that supplies the operation result.

		Returns
		-------
		Callable[..., object]
			The native decorator for the stable results.
		"""
		captured.update(function.__annotations__)
		return function
	def echo(value: str) -> str:
		"""Return the echo for the stable results.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		str
			The echo for the stable results.
		"""
		return value
	original = echo.__annotations__.copy()
	wrapped = wire_signature(native_decorator, output='s', value='s')(echo)
	assert captured == {'value': 's', 'return': 's'}
	assert echo.__annotations__ == original
	assert wrapped('text') == 'text'


def test_wire_decoration_failure_restores_python_annotations() -> None:
	"""Verify wire decoration failure restores python annotations."""
	def native_decorator(function: Callable[..., object]) -> Callable[..., object]:
		"""Return the native decorator for the stable results.

		Parameters
		----------
		function : Callable[..., object]
			Callable that supplies the operation result.

		Returns
		-------
		Callable[..., object]
			The native decorator for the stable results.
		"""
		raise ValueError('Invalid wire signature')
	def echo(value: str) -> str:
		"""Return the echo for the stable results.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		str
			The echo for the stable results.
		"""
		return value
	original = echo.__annotations__.copy()
	with pytest.raises(ValueError): wire_signature(native_decorator, output='s')(echo)
	assert echo.__annotations__ == original
