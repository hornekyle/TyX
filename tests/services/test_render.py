from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	import pytest


from io import BytesIO

from PIL import Image

from tyx.services.rendering import Request, render_equation
from tyx.services.compilation import compile_source as compile_document


def test_real_typst_equation_png(tmp_path: Path) -> None:
	"""Verify real Typst equation PNG.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result = render_equation(Request('$ F = #mass a $', '#let mass = 2', str(tmp_path)))
	assert not result.error, result.error
	with Image.open(BytesIO(result.png)) as image:
		assert image.width > 10 and image.height > 10


def test_render_error_returned() -> None:
	"""Verify render error returned."""
	result = render_equation(Request("$ unknown-function(x) $"))
	assert result.error
	assert result.png is None


def test_relative_import_in_context(tmp_path: Path) -> None:
	"""Verify relative import in context.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path / "values.typ").write_text("#let mass = 3")
	result = render_equation(Request('$ F = #mass a $', '#import "values.typ": mass', str(tmp_path)))
	assert not result.error, result.error


def test_complete_document_compilation() -> None:
	"""Verify complete document compilation."""
	from pathlib import Path
	path = Path(__file__).parents[2] / "examples" / "mechanics.typ"
	pdf = compile_document(path.read_text(), str(path.parent))
	assert pdf.startswith(b"%PDF")


def test_unused_layout_imports_do_not_break_equation(tmp_path: Path) -> None:
	"""Verify unused layout imports do not break equation.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	context = ('#import "../../Tooling/Typst/styler.typ": styler\n'
		'#import "../../Tooling/Typst/accessibility.typ": svg_image\n'
		'#import "../../Tooling/Typst/clues.typ" as clues\n')
	result = render_equation(Request("$ f'(x) approx (f(x+h)-f(x-h))/(2h) $", context, str(tmp_path)))
	assert not result.error, result.error
	assert result.png


def test_parent_import_and_local_data_keep_original_source_base(tmp_path: Path) -> None:
	"""Verify parent import and local data keep original source base.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	directory = tmp_path / 'Course' / 'Notes'
	directory.mkdir(parents=True)
	tooling = tmp_path / 'Tooling'
	tooling.mkdir()
	(tooling / 'math.typ').write_text('#let twice(x) = 2 * x')
	(directory / 'mass.txt').write_text('5')
	context = '#import "../../Tooling/math.typ": twice\n#let mass = int(read("mass.txt"))'
	before = sorted(directory.iterdir())
	result = render_equation(Request('$ #twice(mass) $', context, str(directory)))
	assert not result.error, result.error
	assert result.png
	assert sorted(directory.iterdir()) == before  # No temporary files in the project.


def test_transitive_parent_import_expands_root(tmp_path: Path) -> None:
	"""Verify transitive parent import expands root.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	project = tmp_path / 'Project'
	directory = project / 'Notes'
	directory.mkdir(parents=True)
	tooling = project / 'Tooling'
	tooling.mkdir()
	shared = tmp_path / 'Shared'
	shared.mkdir()
	(shared / 'values.typ').write_text('#let mass = 4')
	(tooling / 'math.typ').write_text('#import "../../Shared/values.typ": mass\n#let force(a) = mass * a')
	result = render_equation(Request('$ #force(3) $', '#import "../Tooling/math.typ": force', str(directory)))
	assert not result.error, result.error


def test_required_missing_import_remains_an_error(tmp_path: Path) -> None:
	"""Verify required missing import remains an error.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result = render_equation(Request('$ #force(3) $', '#import "../../Tooling/missing.typ": force', str(tmp_path)))
	assert result.error
	assert 'missing.typ' in result.error
	assert result.png is None


def test_compilation_keeps_document_base_for_parent_assets(tmp_path: Path) -> None:
	"""Verify compilation keeps document base for parent assets.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	directory = tmp_path / 'Course' / 'Notes'
	directory.mkdir(parents=True)
	assets = tmp_path / 'Assets'
	assets.mkdir()
	(assets / 'value.txt').write_text('Shared text')
	(directory / 'local.txt').write_text('Local text')
	source = '#read("../../Assets/value.txt")\n#read("local.txt")'
	assert compile_document(source, str(directory)).startswith(b'%PDF')


def test_equation_render_uses_native_zoomed_ppi_without_pixel_resizing(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify equation render uses native zoomed ppi without pixel resizing.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import rendering as render
	calls=[]
	def compile(source: str,root: str,**options: Any) -> tuple[bytes, ...]:
		"""Compile the render.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		root : str
			Root directory or owning application for this operation.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		tuple[bytes, ...]
			Fixture or simulated result consumed by the test.
		"""
		calls.append(options);return (b'native-png-unchanged',)
	monkeypatch.setattr(render,'compile_pages',compile)
	request=Request('$x$',zoom=150,ppi=110)
	result=render_equation(request)
	assert result.png==b'native-png-unchanged' and not result.error
	assert calls==[{'ppi':165.0}]
	assert request.key!=Request('$x$',zoom=100,ppi=110).key
