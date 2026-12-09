"""Verify editable table declarations, rectangular data and discarded styling."""
from __future__ import annotations
from pathlib import Path
from collections.abc import Sequence
import pytest
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.core.document import Document
from tyx.core.statistics import document_statistics
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native
from tests.core.test_lyx_import import convert, inset, paragraph


def lyx_table(rows: Sequence[Sequence[str]], columns: int | None=None, *, formatting: bool=False) -> str:
	"""Return the LyX table for the LyX tables.

	Parameters
	----------
	rows : Sequence[Sequence[str]]
		Test case rows supplied to this regression check.
	columns : int | None, optional
		Column definitions used by the table or layout.
	formatting : bool, optional
		Formatting spans or options to apply.

	Returns
	-------
	str
		The LyX table for the LyX tables.
	"""
	count=columns if columns is not None else max(map(len,rows),default=1)
	parts=[f'<lyxtabular version="3" rows="{len(rows)}" columns="{count}">','<features tabularvalignment="middle">']
	parts.extend('<column alignment="right" width="2cm">' if formatting else '<column>' for _ in range(count))
	for row in rows:
		parts.append('<row>')
		for cell in row:
			parts.extend(('<cell alignment="right" topline="true" usebox="none">' if formatting else '<cell>',inset('Text','status collapsed\n'+paragraph('Plain Layout',cell)),'</cell>'))
		parts.append('</row>')
	parts.append('</lyxtabular>')
	return inset('Tabular','\n'.join(parts))


def test_five_column_table_uses_requested_declarations_and_rows(tmp_path: Path) -> None:
	"""Verify five column table uses requested declarations and rows.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	rows=[['Parameter','Symbol','Units','Value','±'],
		['Rod length',inset(r'Formula $L$',''),inset(r'Formula $m$',''),'3.0','0.01'],
		['Rod diameter',inset(r'Formula $D$',''),inset(r'Formula $m m$',''),'10.0','0.001'],
		['Heat generation',inset(r'Formula $\dot{q}_0$',''),inset(r'Formula $\mathrm{MW}/m^3$',''),'100.0','20.0']]
	source=native(paragraph('Standard',lyx_table(rows,formatting=True)))
	document=parse_lyx(source);result=import_lyx(document)
	assert '#let widths = (1fr,auto,auto,auto,auto)' in result.text
	assert '#let alignment = (left,center,center,center,center)' in result.text
	assert '#let header = table.header([Parameter],[Symbol],[Units],[Value],[±])' in result.text
	assert '\t[Rod length], [$L$], [$m$], [3.0], [0.01],\n' in result.text
	assert '\t[Rod diameter], [$D$], [$m m$], [10.0], [0.001],\n' in result.text
	assert '#table(columns:widths,align:alignment,header,..contents)' in result.text
	assert '2cm' not in result.text and 'alignment="right"' not in result.text and 'status collapsed' not in result.text
	assert result.text.count('Rod length')==1 and result.text.count('[Parameter]')==1
	assert document.original_bytes==source
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')
	assert document_statistics(Document(result.text))['tables']==1


@pytest.mark.parametrize('rows,columns,expected',[
	([['Heading']],1,'#let contents = (\n)'),
	([['Heading'],['Body']],1,'\t[Body],\n'),
	([['A','B'],['1','2'],['','4']],2,'\t[], [4],\n'),
	([['A','B'],['1']],2,'\t[1], [],\n'),
	([['A'],['1','2']],1,'\t[1], [2],\n'),
])
def test_single_column_empty_and_ragged_cells_keep_their_positions(rows: list[list[str]], columns: int, expected: str, tmp_path: Path) -> None:
	"""Verify single column empty and ragged cells keep their positions.

	Parameters
	----------
	rows : list[list[str]]
		Test case rows supplied to this regression check.
	columns : int
		Column definitions used by the table or layout.
	expected : str
		Test case expected supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard',lyx_table(rows,columns)))
	assert expected in result.text
	if columns==1 and len(rows[0])==1 and max(map(len,rows))==1:
		assert '#let widths = (1fr,)' in result.text and '#let alignment = (left,)' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_multiple_nested_tables_and_captions_have_independent_declarations(tmp_path: Path) -> None:
	"""Verify multiple nested tables and captions have independent declarations.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	inner=lyx_table([['Inner header'],['Inner value']])
	outer=lyx_table([['Outer A','Outer B'],['Outer value',inner]])
	caption=inset('Caption',paragraph('Plain Layout','Caption text'))
	figure=inset('Float table',paragraph('Plain Layout',outer+caption))
	second=lyx_table([['Separate A','Separate B','Separate C'],['A','B','C']])
	result=convert(paragraph('Standard',figure)+paragraph('Standard',second))
	assert result.text.count('#let widths = ')==3
	for content in ('Inner value','Outer value','Caption text','Separate A'):
		assert result.text.count(content)==1
	assert '#figure(caption: [Caption text' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')
	assert document_statistics(Document(result.text))['tables']==3


def test_multiple_paragraphs_and_deferred_comments_cannot_swallow_cell_closers(tmp_path: Path) -> None:
	"""Verify several paragraphs.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	math=inset(r'Formula $\unknown{x}$','')
	table=lyx_table([['Heading'],['first paragraph\n\\end_layout\n\\begin_layout Plain Layout\nsecond paragraph\n'+math]])
	result=convert(paragraph('Standard',table))
	assert 'first paragraph\n\nsecond paragraph' in result.text
	assert 'untranslated math' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_table_without_rows_is_retained_as_a_comment() -> None:
	"""Verify table without rows is retained as a comment."""
	result=convert(paragraph('Standard',lyx_table([],2)))
	assert 'table without rows' in result.text
	assert '#let widths' not in result.text
