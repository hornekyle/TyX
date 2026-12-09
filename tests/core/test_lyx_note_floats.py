"""Preserve note environments, their contents and external plot imports."""
from __future__ import annotations
from pathlib import Path
import re
from tyx.core.document import Document
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native
from tests.core.test_lyx_import import convert, inset, paragraph
from tests.core.test_lyx_floats import caption


def external(name: str) -> str:
	"""Return the external for the LyX note floats.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.

	Returns
	-------
	str
		The external for the LyX note floats.
	"""
	return inset('External','\ttemplate TikZ\n\tfilename '+name+'.pgf')


def floating(body: str, title: str, name: str) -> str:
	"""Return the floating for the LyX note floats.

	Parameters
	----------
	body : str
		Body content or syntax node being processed.
	title : str
		Title shown for the dialog, document or navigation item.
	name : str
		Name of the requested item, field or resource.

	Returns
	-------
	str
		The floating for the LyX note floats.
	"""
	return inset('Float figure',paragraph('Plain Layout',body+caption(title,name)))


def note(body: str) -> str:
	"""Return the note for the LyX note floats.

	Parameters
	----------
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	str
		The note for the LyX note floats.
	"""
	return inset('Note Note','status open\n'+paragraph('Plain Layout',body))


def test_four_note_wrappers_preserve_four_outer_and_two_inner_floats() -> None:
	"""Verify four note wrappers preserve four outer and two inner floats."""
	first=floating(external('first'),'First caption','fig:first')
	inner_a=floating(external('inner-a'),'Inner A caption','fig:inner-a')
	inner_b=floating(external('inner-b'),'Inner B caption','fig:inner-b')
	group=floating(inner_a+inner_b,'Grouped caption','fig:group')
	third=floating(external('third'),'Third caption','fig:third')
	fourth=floating(external('fourth'),'Fourth caption','fig:fourth')
	source=native(''.join(paragraph('Standard',note(item)) for item in (first,group,third,fourth)))
	document=parse_lyx(source);result=import_lyx(document);index=Document(result.text).index
	assert len(index.figures)==6
	assert result.text.count('#note()[')==4
	assert '#let note' not in result.text
	assert {figure.label.name for figure in index.figures if figure.label}=={'fig:first','fig:group','fig:inner-a','fig:inner-b','fig:third','fig:fourth'}
	for title in ('First caption','Inner A caption','Inner B caption','Grouped caption','Third caption','Fourth caption'):
		assert result.text.count(title)==1
	assert result.text.count('#image(')==5 and '#image("inner-a.svg")' in result.text
	assert document.original_bytes==source


def test_external_tikz_image_records_companion_assumption(tmp_path: Path) -> None:
	"""Verify external tikz image records companion assumption.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard',external('plots/eigenModes')))
	assert '#image("plots/eigenModes.svg")' in result.text
	assert 'plots/eigenModes.pgf' in result.text
	assert any(item.code=='external-image-format' and 'not converted or verified' in item.message for item in result.diagnostics)
	assert not list(tmp_path.iterdir())


def test_float_caption_math_and_references_inside_notes_are_live() -> None:
	"""Verify float caption math and references inside notes are live."""
	ref=inset('CommandInset ref','LatexCommand formatted\nreference "fig:inner"\ncaps "false"')
	inner=floating(external('plot'),'Inner','fig:inner')
	outer=floating(inner,'See '+ref+' '+inset(r'Formula $20\times20$',''),'fig:outer')
	result=convert(paragraph('Standard',note(outer)))
	assert '@fig:inner' in result.text and '$20 × 20$' in result.text
	index=Document(result.text).index
	assert {reference.name for reference in index.references}=={'fig:inner'}
	assert index.problems==([],[])


def test_note_contents_stay_nested_and_do_not_duplicate_floats(tmp_path: Path) -> None:
	"""Verify note contents stay nested and do not duplicate floats.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	macro=inset('FormulaMacro',r'\newcommand{\hidden}{x}')
	figure=floating('Figure body','Caption text','fig:body')
	result=convert(paragraph('Standard',note('private note '+macro+figure))+paragraph('Standard',inset(r'Formula $\hidden$','')))
	assert result.text.count('Figure body')==1 and result.text.count('Caption text')==1
	assert '#note()[\nprivate note' in result.text
	assert 'remaining note content' not in result.text
	assert len(Document(result.text).index.figures)==1
	assert any(item.code=='unsupported-math' for item in result.diagnostics)
	assert compile_source('#let note(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_regular_note_becomes_an_environment_and_external_native_images_convert() -> None:
	"""Verify regular note becomes an environment."""
	result=convert(paragraph('Standard',note('Comment text'))+paragraph('Standard',inset('External','template RasterImage\nfilename image.png')))
	assert '#note()[\nComment text\n]' in result.text
	assert 'unsupported inset Note' not in result.text
	assert '#image("image.png")' in result.text


def test_native_reference_commands_become_typst_references() -> None:
	"""Verify native reference commands become Typst references."""
	for command in ('ref','eqref','formatted'):
		result=convert(paragraph('Standard',inset('CommandInset ref','LatexCommand '+command+'\nreference "fig:plot"')))
		assert '@fig:plot' in result.text and 'LaTeX command '+command not in result.text
	ref=inset('CommandInset ref','LatexCommand formatted\nreference "fig:plot"')
	joined=convert(paragraph('Standard',ref+'suffix'))
	assert '@fig:plot/**/suffix' in joined.text
	assert [item.name for item in Document(joined.text).index.references]==['fig:plot']


def test_nested_notes_preserve_order_and_scope_math_macros(tmp_path: Path) -> None:
	"""Verify nested notes preserve order and scope math macros.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	outer=inset('FormulaMacro',r'\newcommand{\value}{x}')
	inner=inset('FormulaMacro',r'\renewcommand{\value}{y}')
	formula=inset(r'Formula $\value$','')
	body=outer+formula+note(inner+formula)+formula
	result=convert(paragraph('Standard','Before '+note(body)+' After '+formula))
	assert '#note()[\n$x$#note()[\n$y$\n]$x$\n]' in re.sub(r'/\*.*?\*/','',result.text,flags=re.S)
	assert 'Before #note()' in result.text and '] After ' in result.text
	assert any(item.code=='unsupported-math' for item in result.diagnostics)
	assert '#let note' not in result.text and 'status open' not in result.text
	assert compile_source('#let note(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_empty_and_alternate_note_types_use_the_same_environment() -> None:
	"""Verify empty and alternate note types use the same environment."""
	for subtype in ('Note','Comment','Greyedout'):
		result=convert(paragraph('Standard',inset('Note '+subtype,'status collapsed')))
		assert '#note()[\n\n]' in result.text
		assert not result.diagnostics
