"""Real Typst library figure PNGs with Build-root assets and prior imports."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	import pytest


from io import BytesIO
from PIL import Image
from tyx.services.rendering import Request, render_equation
from tyx.core.document import Document
from tyx.services.build import working_directory


def test_real_figure_and_table_png_bytes(tmp_path: Path) -> None:
	"""Verify real figure and table PNG bytes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	for body in ('#rect(width:30pt,height:20pt,fill:red)', '#table(columns:2,[A],[B],[1],[2])'):
		result = render_equation(Request(body, root=str(tmp_path), kind='figure', width=200))
		assert not result.error, result.error
		assert isinstance(result.png, bytes) and result.png.startswith(b'\x89PNG')
		with Image.open(BytesIO(result.png)) as image:
			assert 260 <= image.width <= 270 and image.height > 10


def test_all_prior_imports_and_build_root_for_local_and_absolute_assets(tmp_path: Path) -> None:
	"""Verify all prior imports and build root for local and absolute assets.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	project = tmp_path/'Project';notes=project/'notes';notes.mkdir(parents=True)
	(project/'helper.typ').write_text('#let shape = rect(width:20pt,height:10pt,fill:blue)')
	(project/'unused.typ').write_text('#let unused = 1')
	Image.new('RGB',(24,16),'green').save(project/'plot.png')
	source = '#import "unused.typ": unused\n#import "helper.typ": shape\n#figure(caption:[Caption])[#shape #image("/plot.png")]\n#import "later-missing.typ": later'
	document = Document(source, notes/'main.typ')
	figure = document.index.figures[0]
	context = document.imports_before(figure.span.start)
	assert context == '#import "unused.typ": unused\n#import "helper.typ": shape'
	root = working_directory('..',document)
	assert root == project
	result = render_equation(Request(source[figure.body.start:figure.body.end],context,str(root),kind='figure'))
	assert result.png and not result.error, result.error
	(project/'unused.typ').unlink()
	result = render_equation(Request(source[figure.body.start:figure.body.end],context,str(root),kind='figure'))
	assert 'unused.typ' in result.error  # Figure imports are never pruned as unused.


def test_imports_in_fragments_keep_parent_order_and_skip_comments() -> None:
	"""Verify imports in fragments keep parent order and skip comments."""
	source = '#import "outer.typ": outer\n// #import "fake.typ": fake\n#figure(caption:[])[#import "inner.typ": inner\n#figure(caption:[])[#outer #inner]]'
	document = Document(source)
	outer = document.index.figures[0]
	fragment = document.fragment(outer.body, transparent_indent=True)
	inner = fragment.index.figures[0]
	assert fragment.imports_before(inner.span.start).splitlines() == ['#import "outer.typ": outer', '#import "inner.typ": inner']


def test_figure_errors_returned_without_exceptions_and_root_stays_fixed(tmp_path: Path) -> None:
	"""Verify figure errors returned without exceptions and root stays fixed.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	for request in (Request('#unknown()',kind='figure'), Request('Body',kind='figure',setup_error='Invalid build directory')):
		result = render_equation(request)
		assert result.error and result.png is None
	root=tmp_path/'root';root.mkdir()
	(tmp_path/'outside.typ').write_text('#let value = 2')
	result=render_equation(Request('#value','#import "../outside.typ": value',str(root),kind='figure'))
	assert result.error and result.png is None


def test_figure_zoom_is_native_and_kind_is_part_of_cache_key(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify figure zoom is native and kind is part of cache key.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import rendering as render
	calls=[]
	monkeypatch.setattr(render,'compile_pages',lambda source,root,**options:(calls.append((source,root,options)) or (b'PNG unchanged',)))
	request=Request('#rect()', '#import "all.typ": *',kind='figure',width=180,zoom=150,ppi=110)
	assert render_equation(request).png == b'PNG unchanged'
	assert calls[0][2] == dict(strict_root=True,root_directory='.',ppi=165.0)
	assert 'width: 180pt' in calls[0][0] and '#import "all.typ": *' in calls[0][0]
	assert request.key != Request('#rect()',kind='equation').key


def test_document_relative_parent_paths_inside_explicit_root(tmp_path: Path) -> None:
	"""Verify document relative parent paths inside explicit root.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	project=tmp_path/'Project';notes=project/'Notes';assets=project/'Assets';modules=project/'Modules'
	for directory in (notes,assets,modules):directory.mkdir(parents=True)
	Image.new('RGB',(20,10),'red').save(assets/'plot.png')
	(notes/'local.typ').write_text('#let local = rect(width:5pt,height:5pt)')
	(modules/'helper.typ').write_text('#let label = read("../Assets/label.txt")')
	(assets/'label.txt').write_text('Transitive dependency')
	context='#import "local.typ": local\n#import "../Modules/helper.typ": label'
	body='#local #label #image("../Assets/plot.png") #image("/Assets/plot.png")'
	request=Request(body,context,str(project),kind='figure',source_directory=str(notes))
	result=render_equation(request)
	assert result.png and not result.error,result.error
	assert sorted(path.name for path in notes.iterdir())==['local.typ']
	assert request.key!=Request(body,context,str(project),kind='figure',source_directory=str(project)).key


def test_configured_root_does_not_allow_dependencies_outside_it(tmp_path: Path) -> None:
	"""Verify configured root does not allow dependencies outside it.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	project=tmp_path/'Project';notes=project/'Notes';notes.mkdir(parents=True)
	(tmp_path/'outside.typ').write_text('#let value = 1')
	result=render_equation(Request('#value','#import "../../outside.typ": value',str(project),
		kind='figure',source_directory=str(notes)))
	assert result.error and result.png is None
	result=render_equation(Request('Body',root=str(project),kind='figure',source_directory=str(tmp_path)))
	assert 'Document folder' in result.error and 'outside the preview project root' in result.error


def test_same_relative_body_in_distinct_document_folders(tmp_path: Path) -> None:
	"""Verify same relative body in distinct document folders.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	for name,color in (('First','red'),('Second','blue')):
		directory=tmp_path/name;directory.mkdir()
		Image.new('RGB',(10,10),color).save(directory/'local.png')
	first=Request('#image("local.png")',root=str(tmp_path),kind='figure',source_directory=str(tmp_path/'First'))
	second=Request('#image("local.png")',root=str(tmp_path),kind='figure',source_directory=str(tmp_path/'Second'))
	left,right=render_equation(first),render_equation(second)
	assert left.png and right.png and left.png!=right.png
	assert first.key!=second.key
