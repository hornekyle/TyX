"""Preserve float content in the standard TyX figure convention."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.core.document import Document
from tyx.core.figures import figure_at, is_table_body
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.core.lyx.math_translation import translate_math
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native
from tests.core.test_lyx_import import convert, inset, paragraph
from tests.core.test_lyx_tables import lyx_table


def label(name: str) -> str:
	"""Return the label for the LyX floats.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.

	Returns
	-------
	str
		The label for the LyX floats.
	"""
	return inset('CommandInset label','LatexCommand label\nname "'+name+'"')


def caption(text: str, name: str='') -> str:
	"""Return the caption for the LyX floats.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.
	name : str, optional
		Name of the requested item, field or resource.

	Returns
	-------
	str
		The caption for the LyX floats.
	"""
	return inset('Caption','status collapsed\n'+paragraph('Plain Layout',text+(label(name) if name else '')))


def test_float_caption_body_label_and_figure_editing(tmp_path: Path) -> None:
	"""Verify float caption body label and figure editing.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	body=inset('Float figure','placement H\nwide true\nsideways true\nstatus open\n'+paragraph('Plain Layout','Body content'+caption('Caption '+inset(r'Formula $\alpha$',''),'fig:example')))
	source=native(paragraph('Standard',body));document=parse_lyx(source);result=import_lyx(document)
	assert '#figure(caption: [Caption $α$])[\n\tBody content\n] <fig:example>' in result.text
	for setting in ('placement H','wide true','sideways true','status open','LatexCommand label'):
		assert setting not in result.text
	assert result.text.count('Body content')==1 and result.text.count('Caption $α$')==1
	doc=Document(result.text);figure=doc.index.figures[0]
	assert doc.text[figure.caption.start:figure.caption.end]=='Caption $α$'
	assert figure.label is not None and figure.label.name=='fig:example'
	doc.edit_figure(figure,'Edited caption','Edited body','fig:edited')
	assert 'Edited caption' in doc.text and 'Edited body' in doc.text and '<fig:edited>' in doc.text
	assert document.original_bytes==source
	assert compile_source(result.text+'\nSee @fig:example.',tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('kind',['Float figure','Float table','Float algorithm','Float CustomFloat','Wrap figure'])
def test_every_float_has_an_editable_caption_field(kind: str, tmp_path: Path) -> None:
	"""Verify every float has an editable caption field.

	Parameters
	----------
	kind : str
		Category identifying the source construct or requested operation.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard',inset(kind,'status collapsed\nplacement r\nlines 12\n'+paragraph('Plain Layout','Retained body'))))
	assert '#figure(caption: [])[\n\tRetained body\n]' in result.text
	assert '#CustomFloat' not in result.text and 'placement r' not in result.text and 'lines 12' not in result.text
	assert len(Document(result.text).index.figures)==1
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_nested_float_captions_and_following_labels_have_correct_owners(tmp_path: Path) -> None:
	"""Verify nested float captions and following labels have correct owners.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	inner=inset('Float figure',paragraph('Plain Layout','Inner body'+caption('Inner caption')))
	outer=inset('Float figure',paragraph('Plain Layout','Outer body'+caption('Outer caption','fig:outer')+inner+label('fig:inner')))
	result=convert(paragraph('Standard',outer))
	figures=Document(result.text).index.figures
	assert len(figures)==2
	fields={figure.label.name:result.text[figure.caption.start:figure.caption.end] for figure in figures if figure.label}
	assert fields=={'fig:outer':'Outer caption','fig:inner':'Inner caption'}
	assert result.text.count('Inner caption')==1 and result.text.count('Outer caption')==1
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_captionless_outer_float_does_not_steal_child_caption(tmp_path: Path) -> None:
	"""Verify captionless outer float does not steal child caption.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	inner=inset('Float figure',paragraph('Plain Layout','Inner'+caption('Only child caption','fig:child')))
	outer=inset('Float figure',paragraph('Plain Layout',inner))
	result=convert(paragraph('Standard',outer+label('fig:parent')))
	first=figure_at(result.text,result.text.index('#figure'))
	assert first is not None and result.text[first.caption.start:first.caption.end]==''
	assert first.label is not None and first.label.name=='fig:parent'
	assert result.text.count('Only child caption')==1
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_table_float_remains_a_labeled_table_with_editable_declarations(tmp_path: Path) -> None:
	"""Verify table float remains a labeled table with editable declarations.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	rows=lyx_table([['Parameter','Value'],['Length','3.0']])
	result=convert(paragraph('Standard',inset('Float table','placement htbp\n'+paragraph('Plain Layout',rows+caption('Measurements','tab:data')))))
	doc=Document(result.text);figure=doc.index.figures[0]
	assert '#let widths = (1fr,auto)' in result.text
	assert '<tab:data>' in result.text and 'placement htbp' not in result.text
	assert is_table_body(result.text[figure.body.start:figure.body.end])
	assert any(target.kind=='table' and target.label and target.label.name=='tab:data' for target in doc.index.targets)
	assert compile_source(result.text+'\nSee @tab:data.',tmp_path).startswith(b'%PDF')


def test_multiple_captions_and_invalid_labels_preserve_content(tmp_path: Path) -> None:
	"""Verify multiple captions and invalid labels preserve content.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	float_source=inset('Float figure',paragraph('Plain Layout','Body'+caption('First caption','bad label')+caption('Second caption')))
	result=convert(paragraph('Standard',float_source))
	assert result.text.count('First caption')==1 and result.text.count('Second caption')==1
	assert 'name "bad label"' in result.text and '<bad label>' not in result.text
	assert any(item.code=='float-label' for item in result.diagnostics)
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_unowned_caption_and_label_text_are_not_removed() -> None:
	"""Verify unowned caption and label text are not removed."""
	result=convert(paragraph('Standard',caption('Standalone caption')+label('not-a-float')))
	assert 'Standalone caption' in result.text
	assert '<not-a-float>' in result.text and 'LatexCommand label' not in result.text


@pytest.mark.parametrize('source',[
	r'\begin{equation}\displaystyle\lyxlock x^2\tag{\unhandledTag{A}}\raisetag{6pt}\setlength{\abovedisplayskip}{9pt}\label{eq:x}\end{equation}',
	r'\[\allowdisplaybreaks[4]x^2\displaybreak[1]\tag*{A}\label{eq:x}\]',
	r'\[x\nonumber\textstyle^2\label{eq:x}\]',
	r'$$x^2\eqno(A.1)\label{eq:x}$$',
	r'\begin{equation*}\shoveleft{x^2}\addtocounter{equation}{4}\numberwithin{equation}{section}\label{eq:x}\end{equation*}',
])
def test_equation_settings_are_ignored_without_changing_math_or_labels(source: str, tmp_path: Path) -> None:
	"""Verify equation settings are ignored without changing math or labels.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=translate_math(source)
	assert result.complete,result.diagnostics
	assert result.code=='$ x^2 $ <eq:x>'
	assert compile_source(result.code,tmp_path).startswith(b'%PDF')


def test_unlabeled_alignments_stay_one_native_equation() -> None:
	"""Verify unlabeled alignments stay one native equation."""
	result=translate_math(r'\begin{align}a&=1\notag\\b&=2\tag{\custom{B}}\end{align}')
	assert result.complete and '#math.equation' not in result.code
	assert result.code.count('$')==2 and ' & ' in result.code and '\\' in result.body
	assert 'custom' not in result.code
