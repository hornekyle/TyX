"""Import document labels/references while discarding LyX front matter."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.core.document import Document
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native
from tests.core.test_lyx_floats import caption, label
from tests.core.test_lyx_import import convert, inset, paragraph


def raw(command: str) -> str:
	"""Return the raw for the LyX labels.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.

	Returns
	-------
	str
		The raw for the LyX labels.
	"""
	return inset('ERT','status collapsed\n'+paragraph('Plain Layout',command.replace('\\','\\backslash\n')))


def reference(name: str, command: str='ref') -> str:
	"""Return the reference for the LyX labels.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	command : str, optional
		Command name, callback or source command to process.

	Returns
	-------
	str
		The reference for the LyX labels.
	"""
	return inset('CommandInset ref','LatexCommand '+command+'\nreference "'+name+'"')


def test_header_and_front_matter_are_omitted_without_conversion_side_effects(tmp_path: Path) -> None:
	"""Verify header and front matter are omitted without conversion side effects.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	header='\\begin_preamble\n\\newcommand{\\hidden}{PREAMBLE}\n\\end_preamble\n\\font_roman "FRONT_FONT"\n'
	metadata=paragraph('Title',inset('Flex Unwanted',paragraph('Plain Layout',inset(r'Formula $\unsupported$',''))))
	metadata+=paragraph('Author','AUTHOR_TEXT')+paragraph('Abstract','ABSTRACT_TEXT')
	body=metadata+paragraph('Section','Retained heading')+paragraph('Standard','Retained text')
	source=native(body,header);parsed=parse_lyx(source);result=import_lyx(parsed)
	for discarded in ('FRONT_FONT','PREAMBLE','Unwanted','unsupported','AUTHOR_TEXT','ABSTRACT_TEXT','document header','begin_header'):
		assert discarded not in result.text
	assert not result.diagnostics
	assert '= Retained heading\n\nRetained text' in result.text
	assert parsed.original_bytes==source and 'PREAMBLE' in parsed.metadata.preamble
	assert compile_source('#set heading(numbering: "1.")\n#set math.equation(numbering: "(1)")\n#set page(numbering: "1")\n'+result.text,tmp_path).startswith(b'%PDF')


def test_raw_front_matter_is_discarded_but_other_latex_remains() -> None:
	"""Verify raw front matter is discarded but other latex remains."""
	result=convert(paragraph('Standard',raw(r'\title[Short]{A {nested} title}\author{Person}\maketitle')+raw(r'\unknown{Keep me}')))
	assert 'nested' not in result.text and 'Person' not in result.text and 'maketitle' not in result.text
	assert r'unknown{Keep me}' in result.text
	# A command containing useful content outside the metadata is deferred whole.
	mixed=convert(paragraph('Standard',raw(r'\title{Title}\label{sec:kept}')))
	assert 'sec:kept' in mixed.text


def test_native_heading_equation_and_figure_targets_resolve(tmp_path: Path) -> None:
	"""Verify native heading equation and figure targets resolve.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	body=paragraph('Section','Introduction'+label('sec:intro'))
	body+=paragraph('Standard',inset(r'Formula \[x=1\label{eq:x}\]',''))
	body+=paragraph('Standard',inset('Float figure',paragraph('Plain Layout','Body'+caption('Caption','fig:x'))))
	body+=paragraph('Standard','See '+reference('sec:intro')+', '+reference('eq:x','eqref')+' and '+reference('fig:x')+'.')
	result=convert(body);index=Document(result.text).index
	assert {target.label.name for target in index.targets if target.label}=={'sec:intro','eq:x','fig:x'}
	assert {ref.name for ref in index.references}=={'sec:intro','eq:x','fig:x'}
	assert index.problems==([],[])
	assert 'LatexCommand' not in result.text
	assert compile_source('#set heading(numbering: "1.")\n#set math.equation(numbering: "(1)")\n#set page(numbering: "1")\n'+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('command',['ref','eqref','formatted','vref','prettyref','pageref','vpageref','labelonlyref'])
def test_reference_variants_use_native_calls(command: str, tmp_path: Path) -> None:
	"""Verify reference variants use native calls.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Section','Target'+label('sec:target'))+paragraph('Standard',reference('sec:target',command)+'suffix'))
	assert {item.name for item in Document(result.text).index.references}=={'sec:target'}
	assert '@sec:target/**/suffix' in result.text and '#ref(' not in result.text
	assert compile_source('#set heading(numbering: "1.")\n#set math.equation(numbering: "(1)")\n#set page(numbering: "1")\n'+result.text,tmp_path).startswith(b'%PDF')


def test_raw_labels_and_references_share_float_ownership_and_indexing(tmp_path: Path) -> None:
	"""Verify raw labels and references share float ownership and indexing.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	body=paragraph('Section','Heading'+raw(r'\label{sec:raw}'))
	body+=paragraph('Standard',inset('Float figure',paragraph('Plain Layout','Body'+caption('Caption')+raw(r'\label{fig:raw}'))))
	body+=paragraph('Standard',raw(r'\ref{sec:raw}')+' and '+raw(r'\ref{fig:raw}')+'.')
	result=convert(body);index=Document(result.text).index
	assert '#figure(caption: [Caption])[\n\tBody\n] <fig:raw>' in result.text
	assert index.problems==([],[])
	assert len(index.references)==2
	assert compile_source('#set heading(numbering: "1.")\n#set math.equation(numbering: "(1)")\n#set page(numbering: "1")\n'+result.text,tmp_path).startswith(b'%PDF')


def test_invalid_label_and_reference_are_diagnosed_and_retained(tmp_path: Path) -> None:
	"""Verify invalid label and reference are diagnosed and retained.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard',label('invalid label')+reference('invalid label')))
	assert '<invalid label>' not in result.text
	assert 'name "invalid label"' in result.text and 'reference "invalid label"' in result.text
	assert sum(item.code=='invalid-label' for item in result.diagnostics)==2
	assert compile_source('#set heading(numbering: "1.")\n#set math.equation(numbering: "(1)")\n#set page(numbering: "1")\n'+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('suffix',['word','.word',':word','-word','_word','.',' and more'])
def test_reference_boundaries_preserve_the_target_and_adjacent_text(suffix: str, tmp_path: Path) -> None:
	"""Verify reference boundaries preserve the target and adjacent text.

	Parameters
	----------
	suffix : str
		Trailing content or identifier suffix retained by the operation.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Section','Heading'+label('sec:target'))+paragraph('Standard',reference('sec:target')+suffix))
	index=Document(result.text).index
	assert [item.name for item in index.references]==['sec:target']
	assert '#ref(' not in result.text
	assert compile_source('#set heading(numbering: "1.")\n'+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('command',['ref','eqref','pageref'])
def test_math_references_use_native_at_syntax(command: str, tmp_path: Path) -> None:
	"""Verify math references use native at syntax.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	body=paragraph('Standard',inset(r'Formula \[x=1\label{eq:target}\]',''))
	body+=paragraph('Standard',inset('Formula $\\'+command+'{eq:target}$',''))
	result=convert(body)
	assert '$#[@eq:target]$' in result.text and '#ref(' not in result.text
	assert [item.name for item in Document(result.text).index.references]==['eq:target']
	assert compile_source('#set math.equation(numbering: "(1)")\n'+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('command',['ref','eqref','pageref','vref','vpageref','prettyref','labelonlyref'])
def test_raw_latex_references_use_native_at_syntax(command: str) -> None:
	"""Verify raw latex references use native at syntax.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	"""
	result=convert(paragraph('Standard',raw('\\'+command+'{sec:target}')))
	assert '@sec:target' in result.text and '#ref(' not in result.text


def test_math_reference_index_skips_strings_comments_and_escapes() -> None:
	"""Verify math reference index skips strings comments and escapes."""
	source='$ #[@eq:live] + "@eq:string" /* @eq:comment */ + \\@eq:escaped $'
	assert [item.name for item in Document(source).index.references]==['eq:live']
