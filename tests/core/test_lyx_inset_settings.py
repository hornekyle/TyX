"""Filter inset boilerplate without filtering literal document content."""
from __future__ import annotations
from pathlib import Path
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native
from tests.core.test_lyx_import import convert, inset, paragraph


def test_deferred_inset_settings_are_filtered_by_structural_context(tmp_path: Path) -> None:
	"""Verify deferred inset settings are filtered by structural context.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	box=inset('Box Boxed','position "t"\nhor_pos "c"\nwidth "100col%"\nheight "1in"\nuse_parbox 0\nfuture-property important\n'+paragraph('Plain Layout','Box content'))
	note=inset('Note Note','status collapsed\n'+paragraph('Plain Layout','status collapsed\n'+box))
	source=native(paragraph('Standard',note))
	document=parse_lyx(source);result=import_lyx(document)
	assert result.text.count('status collapsed')==1  # Literal paragraph text.
	assert 'position "t"' not in result.text and '100col%' not in result.text
	assert 'use_parbox' not in result.text and 'future-property important' in result.text
	assert 'Box content' in result.text
	assert document.original_bytes==source and document.raw(document.root)==source.decode()
	assert compile_source('#let note(body) = body\n#let Box-Boxed(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_math_and_latex_payload_lines_resembling_settings_remain_exact(tmp_path: Path) -> None:
	"""Verify math and latex payload lines resembling settings remain exact.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	formula=inset('Formula \\[','\\unknownmacro\nstatus collapsed\ndisplay false\n\\]')
	latex=inset('ERT','status open\n'+paragraph('Plain Layout','status open\nlyxscale 50\ndisplay false'))
	result=convert(paragraph('Standard',formula+latex))
	assert 'status collapsed\ndisplay false\n\\]' in result.text
	assert result.text.count('status open')==1
	assert 'lyxscale 50\ndisplay false' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_graphics_drop_display_settings_and_defaults_without_warnings() -> None:
	"""Verify graphics drop display settings and defaults without warnings."""
	graphics=inset('Graphics','filename diagram.png\nwidth 50col%\nlyxscale 75\ndisplay false\ngroupId screenshots\nstatus collapsed\nrotateAngle 0\nscale 100\nclip false\ndraft false\nnoUnzip 0')
	result=convert(paragraph('Standard',graphics))
	assert '#image("diagram.png", width: 50%)' in result.text
	assert 'image options' not in result.text
	assert not any(item.code=='image-options' for item in result.diagnostics)
	for setting in ('lyxscale','display false','groupId','status collapsed','rotateAngle','scale 100','clip false','draft false','noUnzip'):
		assert setting not in result.text


def test_graphics_comments_only_unmapped_options_and_keep_unknown_values() -> None:
	"""Verify graphics comments only unmapped options and keep unknown values."""
	graphics=inset('Graphics','filename diagram.png\nwidth 20mm\nheight unsupported\nlyxscale 75\nrotateAngle 90\nfuture-option first\nfuture-option second')
	result=convert(paragraph('Standard',graphics))
	assert result.text.count('diagram.png')==1 and result.text.count('20mm')==1
	assert 'height unsupported' in result.text and 'rotateAngle 90' in result.text
	assert 'future-option first\nfuture-option second' in result.text
	assert 'lyxscale' not in result.text
	assert any(item.code=='image-options' for item in result.diagnostics)


def test_table_comments_keep_unknown_properties_without_repeating_cells(tmp_path: Path) -> None:
	"""Verify table comments keep unknown properties without repeating cells.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	table=inset('Tabular','<lyxtabular version="3" rows="1" columns="1">\n<features tabularvalignment="middle">\n<column alignment="left" width="2cm">\n<row>\n<cell alignment="left" topline="true" usebox="none" multicolumn="1" future-cell="value">\n'+inset('Text','status collapsed\n'+paragraph('Plain Layout','Unique cell contents'))+'</cell>\n</row>\n</lyxtabular>')
	result=convert(paragraph('Standard',table))
	assert result.text.count('Unique cell contents')==1
	assert 'multicolumn=' not in result.text and 'future-cell="value"' in result.text
	assert any(item.code=='table-spans-flattened' for item in result.diagnostics)
	for setting in ('status collapsed','alignment=','usebox=','topline=','width="2cm"','<lyxtabular'):
		assert setting not in result.text
	assert any(item.code=='table-formatting' for item in result.diagnostics)
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_plain_table_needs_no_formatting_comment_or_warning(tmp_path: Path) -> None:
	"""Verify plain table needs no formatting comment or warning.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	table=inset('Tabular','<lyxtabular version="3" rows="1" columns="1">\n<features tabularvalignment="middle">\n<column alignment="left">\n<row>\n<cell multicolumn="0" multirow="0" valignment="top">\n'+inset('Text',paragraph('Plain Layout','Cell'))+'</cell>\n</row>\n</lyxtabular>')
	result=convert(paragraph('Standard',table))
	assert 'table properties' not in result.text
	assert not any(item.code=='table-formatting' for item in result.diagnostics)
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_literal_breaks_survive_nested_note_insets() -> None:
	"""Preserve line and page breaks inside custom note environments."""
	body = 'Before'+inset('Newline newline', '')+'After'+inset('Newpage newpage', '')+'End'
	result = convert(paragraph('Standard', inset('Note Note', paragraph('Plain Layout', body))))
	assert '#note()[' in result.text
	assert 'Before\\\nAfter' in result.text
	assert '#pagebreak()' in result.text
	assert 'End' in result.text
	assert not any(item.code == 'unsupported-inset' for item in result.diagnostics)
