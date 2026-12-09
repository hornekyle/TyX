"""Verify basic conversion without guessing custom or TeX semantics."""
from __future__ import annotations
import gzip
from pathlib import Path
import pytest
from tyx.core.lyx import parse_lyx
from tyx.core.lyx.importer import LyXImport, import_lyx
from tyx.services.lyx import import_lyx_file
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native


def paragraph(name: str, body: str) -> str:
	"""Return the paragraph for the LyX import.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	str
		The paragraph for the LyX import.
	"""
	return '\\begin_layout '+name+'\n'+body+'\n\\end_layout\n'


def inset(name: str, body: str) -> str:
	"""Return the inset for the LyX import.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	str
		The inset for the LyX import.
	"""
	return '\n\\begin_inset '+name+'\n'+body+'\n\\end_inset\n'


def convert(body: str) -> LyXImport:
	"""Convert the LyX import.

	Parameters
	----------
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	LyXImport
		Fixture or simulated result consumed by the test.
	"""
	return import_lyx(parse_lyx(native(body)))


def test_paragraphs_headings_and_font_state_use_native_markup(tmp_path: Path) -> None:
	"""Verify paragraphs headings and font state use native markup.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	body=paragraph('Section','Introduction')+paragraph('Standard','normal \n\\series bold\nbold\n\\emph on\n both\n\\series default\n italic\n\\emph default\n normal')
	result=convert(body)
	assert '= Introduction\n\nnormal *bold* *_both_* _italic_ normal' in result.text
	assert '#emph' not in result.text and '#strong' not in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_native_wrapping_is_not_a_paragraph_or_inserted_space(tmp_path: Path) -> None:
	"""Verify native wrapping is not a paragraph or inserted space.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard','a longword\ncontinued\n sentence.')+paragraph('Standard','literal # * _ [ ] $ @ < > / + - = \\backslash'))
	assert 'longwordcontinued sentence.' in result.text
	assert '\\# \\* \\_ \\[ \\] \\$ \\@' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_nested_lists_and_definitions_use_markup(tmp_path: Path) -> None:
	"""Verify nested lists and definitions use markup.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	body=paragraph('Itemize','first')+'\\begin_deeper\n'+paragraph('Enumerate','nested one')+paragraph('Enumerate','nested two')+'\\end_deeper\n'+paragraph('Itemize','second')+paragraph('Description','Term explanation')+paragraph('Definition','Another description')
	result=convert(body)
	assert '- first\n  + nested one\n  + nested two\n- second' in result.text
	assert '/ Term: explanation\n/ Another: description' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_custom_layouts_and_flex_keep_arguments_and_body(tmp_path: Path) -> None:
	"""Verify custom layouts and flex keep arguments and body.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	argument=inset('Argument 1',paragraph('Plain Layout','optional text'))
	body=paragraph('My Environment',argument+'Body '+inset('Flex CustomInline',paragraph('Plain Layout','inner')))
	result=convert(body)
	assert '#My-Environment([optional text\n])[\nBody #CustomInline()[\ninner\n]\n]' in result.text
	assert '#let' not in result.text
	assert any(item.code=='custom-environment' for item in result.diagnostics)
	preamble='#let My-Environment(arg, body) = body\n#let CustomInline(body) = body\n'
	assert compile_source(preamble+result.text,tmp_path).startswith(b'%PDF')
	flex=convert(paragraph('Standard',inset('Flex Wrapper',paragraph('Plain Layout',argument+'body only'))))
	assert '#Wrapper([optional text\n])[\nbody only\n]' in flex.text
	assert flex.text.count('optional text')==1


def test_definition_terms_can_contain_custom_insets_and_font_changes(tmp_path: Path) -> None:
	"""Verify definition terms can contain custom insets and font changes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	term=inset('Flex Code',paragraph('Plain Layout','-R <pattern>'))
	result=convert(paragraph('Labeling','\\labelwidthstring -R\n'+term+' Run selected tests.')+paragraph('Description','\\series bold\nTerm description\n\\series default'))
	assert '/ #Code()[\n  \\-R \\<pattern\\>\n  ]: Run selected tests.' in result.text
	assert '/ *Term*: *description*' in result.text
	assert compile_source('#let Code(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_math_translates_while_front_matter_is_discarded(tmp_path: Path) -> None:
	"""Verify math translates while front matter is discarded.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	formula=inset('Formula \\[','\\frac{a}{b}\n\\]')
	latex=inset('ERT','status collapsed\n'+paragraph('Plain Layout','\\backslash\nauthor{Someone}'))
	result=convert(paragraph('Title','My title')+paragraph('Author','Me')+paragraph('Standard','Before '+formula+' after '+latex))
	assert '$ frac(a, b) $' in result.text
	assert 'My title' not in result.text and 'Me' not in result.text
	assert '\\frac{a}{b}' not in result.text and 'Someone' not in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_comment_delimiters_cannot_activate_deferred_source(tmp_path: Path) -> None:
	"""Verify comment delimiters cannot activate deferred source.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard','Before '+inset('Formula $x$','*/ #panic("executed") /*')+' after'))
	assert '// */ #panic("executed") /*' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_graphics_use_image_with_quoted_paths_and_native_sizes(tmp_path: Path) -> None:
	"""Verify graphics use image with quoted paths and native sizes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	(tmp_path/'images').mkdir();Image.new('RGB',(4,4)).save(tmp_path/'images'/'a b.png')
	result=convert(paragraph('Standard',inset('Graphics','\tfilename images/a b.png\n\twidth 50col%\n\theight 2cm\n\trotateAngle 90')))
	assert '#image("images/a b.png", width: 50%, height: 2cm)' in result.text
	assert 'rotateAngle 90' in result.text and any(item.code=='image-options' for item in result.diagnostics)
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_latex_image_command_uses_image_and_other_latex_stays_commented(tmp_path: Path) -> None:
	"""Verify latex image command uses image and other latex stays commented.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	Image.new('RGB',(4,4)).save(tmp_path/'image.png')
	latex=inset('ERT','status collapsed\n'+paragraph('Plain Layout','\\backslash\nincludegraphics[width=0.5\\backslash\ntextwidth]{image.png}'))
	result=convert(paragraph('Standard',latex))
	assert '#image("image.png", width: 50%)' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_special_characters_can_appear_inside_native_text(tmp_path: Path) -> None:
	"""Verify special characters can appear inside native text.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard','Using \\SpecialChar LyX\n and \\SpecialChar LaTeX\n with \\SpecialChar ldots\n'))
	assert 'Using LyX and LaTeX with …' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_figure_caption_and_table_cells_are_not_duplicated(tmp_path: Path) -> None:
	"""Verify figure caption and table cells are not duplicated.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	caption=inset('Caption',paragraph('Plain Layout','Figure caption'))
	figure=inset('Float figure',paragraph('Plain Layout','Figure body\n'+caption))
	table=inset('Tabular','<lyxtabular version="3" rows="1" columns="1">\n<features>\n<column>\n<row>\n<cell>\n'+inset('Text',paragraph('Plain Layout','Cell text'))+'</cell>\n</row>\n</lyxtabular>')
	result=convert(paragraph('Standard',figure)+paragraph('Standard',table))
	assert result.text.count('Figure caption')==1 and '#figure(caption: [Figure caption' in result.text
	assert '#let widths = (1fr,)' in result.text and '#let header = table.header([Cell text])' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_deep_import_and_invalid_input() -> None:
	"""Verify deep import and invalid input."""
	source=native('\\begin_deeper\n'*1100+paragraph('Standard','text')+'\\end_deeper\n'*1100)
	assert 'text' in import_lyx(parse_lyx(source)).text
	with pytest.raises(ValueError,match='malformed'):import_lyx(parse_lyx(b'not LyX'))


def test_import_file_never_writes_or_loads_assets(tmp_path: Path) -> None:
	"""Verify import file never writes or loads assets.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'original.lyx'
	source=gzip.compress(native(paragraph('Standard',inset('Graphics','filename absent.png'))))
	path.write_bytes(source);before=path.stat().st_mtime_ns
	result=import_lyx_file(path)
	assert '#image("absent.png")' in result.text
	assert path.read_bytes()==source and path.stat().st_mtime_ns==before
	assert list(tmp_path.iterdir())==[path]
