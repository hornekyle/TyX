"""Preserve PythonTeX literals and recursively convert unfamiliar wrappers."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.core.document import Document
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.core.lyx.pythontex import BLOCK_INSETS, INLINE_INSETS
from tyx.services.compilation import compile_source
from tests.core.test_lyx import native
from tests.core.test_lyx_import import convert, inset, paragraph
from tests.core.test_lyx_floats import caption
from tests.core.test_lyx_labels import label, reference


def python_inset(name: str, lines: list[str], session: str | None=None) -> str:
	"""Return the python inset for the LyX pythontex.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	lines : list[str]
		Source lines or line numbers being processed.
	session : str | None, optional
		Shared document or editing session for this operation.

	Returns
	-------
	str
		The python inset for the LyX pythontex.
	"""
	argument=inset('Argument 1','status open\n'+paragraph('Plain Layout',session)) if session is not None else ''
	body=''.join(paragraph('Plain Layout',(argument if number==0 else '')+line) for number,line in enumerate(lines))
	return inset('Flex '+name,'status collapsed\n'+body)


@pytest.mark.parametrize('name',sorted(BLOCK_INSETS))
def test_module_block_insets_preserve_python_and_session(name: str, tmp_path: Path) -> None:
	"""Verify module block insets preserve python and session.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	lines=['for i in range(3):','    print(i, "# * _ $ @ []")','','    value = 2**i  # comment']
	result=convert(paragraph('Standard',python_inset(name,lines,'session_one')))
	assert '#'+name+'([session\\_one\n])[\n```python\n'+'\n'.join(lines)+'\n```\n]' in result.text
	assert 'status collapsed' not in result.text and '#let' not in result.text
	assert not Document(result.text).index.references
	assert compile_source('#let '+name+'(session, body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('name',sorted(INLINE_INSETS))
def test_module_inline_insets_keep_literal_expressions(name: str, tmp_path: Path) -> None:
	"""Verify module inline insets keep literal expressions.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('Standard','Before '+python_inset(name,['data["a_b"] ** 2'])+' after'))
	assert '#'+name+'()[\n`data["a_b"] ** 2`\n]' in result.text
	assert 'Before ' in result.text and ' after' in result.text
	assert compile_source('#let '+name+'(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_print_pythontex_preserves_the_output_request_as_a_custom_environment(tmp_path: Path) -> None:
	"""Verify print pythontex retains the output request as a custom environment.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=convert(paragraph('PrintPythonTeX','session-name'))
	assert '#PrintPythonTeX()[\nsession\\-name\n]' in result.text
	assert compile_source('#let PrintPythonTeX(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_code_preserves_native_newlines_backslashes_tabs_and_blank_lines(tmp_path: Path) -> None:
	"""Verify code preserves native newlines backslashes tabs and blank lines.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	line='value = "'+r'\backslash'+'\nn"'+inset('Newline newline','')+inset('space \\tab{}','')+'print(value)'
	result=convert(paragraph('Standard',python_inset('PyCode',[line,'','  trailing  '],'')))
	assert 'value = "\\n"\n\tprint(value)\n\n  trailing  ' in result.text
	assert '#PyCode([\n])' in result.text
	assert compile_source('#let PyCode(session, body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_python_backticks_cannot_close_raw_content(tmp_path: Path) -> None:
	"""Verify python backticks cannot close raw content.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	code='text = "``` #panic(123) ```"'
	result=convert(paragraph('Standard',python_inset('PyCode',[code])))
	assert '````python\n'+code+'\n````' in result.text
	assert compile_source('#let PyCode(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_physical_wrapping_does_not_become_a_python_newline() -> None:
	"""Verify physical wrapping does not become a python newline."""
	result=convert(paragraph('Standard',python_inset('PyCode',['long_variable_na\nme = 1'])))
	assert 'long_variable_name = 1' in result.text


def test_nested_unknown_wrappers_keep_arguments_math_figures_labels_and_order(tmp_path: Path) -> None:
	"""Verify nested unknown wrappers keep arguments math figures labels.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	arg=inset('Argument 1',paragraph('Plain Layout','argument'))
	figure=inset('Float figure',paragraph('Plain Layout','Figure body'+caption('Caption','fig:nested')))
	inner=paragraph('Unknown Layout',arg+'Inner '+inset(r'Formula $\alpha$','')+figure+reference('fig:nested'))
	body=inset('Mystery Wrapper','status collapsed\nfuture-property retained\n'+paragraph('Plain Layout','Before')+inner+paragraph('Plain Layout','After'))
	result=convert(paragraph('Standard',inset('Flex Outer',paragraph('Plain Layout',body))))
	assert '#Outer()[\n#Mystery-Wrapper()[\n' in result.text
	assert '#Unknown-Layout([argument\n])[\nInner $α$' in result.text
	assert result.text.count('Figure body')==1 and result.text.count('Caption')==1
	assert result.text.index('Before')<result.text.index('Inner')<result.text.index('After')
	assert 'future-property retained' in result.text and 'status collapsed' not in result.text
	assert 'begin_inset Mystery' not in result.text
	index=Document(result.text).index
	assert index.problems==([],[]) and len(index.figures)==1 and len(index.references)==1
	setup='#let Outer(body) = body\n#let Mystery-Wrapper(body) = body\n#let Unknown-Layout(arg, body) = body\n'
	assert compile_source(setup+result.text,tmp_path).startswith(b'%PDF')


def test_python_insets_and_unknown_wrappers_can_nest_in_both_directions(tmp_path: Path) -> None:
	"""Verify python insets and unknown wrappers can nest in both directions.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	nested=inset('Flex UnknownInner',paragraph('Plain Layout','Nested body '+inset(r'Formula $\beta$','')))
	code=python_inset('PyCode',['x = 1',nested,'y = 2'])
	result=convert(paragraph('UnknownOuter',code))
	assert '#UnknownOuter()[\n#PyCode()[' in result.text
	assert '#UnknownInner()[\nNested body $β$\n]' in result.text
	assert '```python\nx = 1\n' in result.text and 'y = 2\n```' in result.text
	assert 'begin_inset Flex UnknownInner' not in result.text
	setup='#let UnknownOuter(body) = body\n#let PyCode(body) = body\n#let UnknownInner(body) = body\n'
	assert compile_source(setup+result.text,tmp_path).startswith(b'%PDF')


def test_python_raw_ert_is_literal_and_does_not_define_math_macros() -> None:
	"""Verify python raw ert is literal and does not define math macros."""
	ert=inset('ERT','status collapsed\n'+paragraph('Plain Layout',r'\backslash'+'\nnewcommand{'+r'\backslash'+'\nhidden}{x}'))
	result=convert(paragraph('Standard',python_inset('PyCode',[ert]))+paragraph('Standard',inset(r'Formula $\hidden$','')))
	assert r'\newcommand{\hidden}{x}' in result.text
	assert any(item.code=='unsupported-math' for item in result.diagnostics)


def test_empty_code_and_deep_unknown_environments_are_preserved() -> None:
	"""Verify empty code and deep unknown environments are preserved."""
	result=convert(paragraph('Standard',python_inset('PyCode',[''])))
	assert '#PyCode()[\n```python\n\n```\n]' in result.text
	body=paragraph('Plain Layout','Bottom')
	for number in range(1050):body=paragraph('Plain Layout',inset('Flex Unknown'+str(number),body))
	source=native(body);parsed=parse_lyx(source);imported=import_lyx(parsed)
	assert imported.text.count('#Unknown')==1050 and imported.text.count('Bottom')==1
	assert parsed.original_bytes==source


@pytest.mark.parametrize('source',['x ** 2','  x  ','','x\ny','text = "`"','text = "```"\nvalue = 2'])
@pytest.mark.parametrize('block',[False,True])
def test_native_raw_fences_preserve_text_and_inline_or_block_behavior(source: str, block: bool) -> None:
	"""Verify native raw fences preserve text and inline or block behavior.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.
	block : bool
		Indexed figure or command whose content is being processed.
	"""
	import json
	import typst
	from tyx.core.lyx.pythontex import raw_python
	code=raw_python(source,block=block)
	if block or '`' not in source:assert '#raw(' not in code
	if block:assert code.startswith('```')
	elif '`' not in source:assert code=='`'+source+'`'
	raws=json.loads(typst.query(code.encode(),'raw'))
	assert len(raws)==1 and raws[0]['text']==source and raws[0]['block']==block


@pytest.mark.parametrize('name',sorted(BLOCK_INSETS|INLINE_INSETS))
@pytest.mark.parametrize('casing',['lower','upper','original'])
def test_pythontex_flex_names_match_without_case_sensitivity(name: str, casing: str, tmp_path: Path) -> None:
	"""Verify pythontex flex names match without case sensitivity.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	casing : str
		Test case casing supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	spelling=name.lower() if casing=='lower' else name.upper() if casing=='upper' else name
	result=convert(paragraph('Standard',python_inset(spelling,['value = data["a_b"] ** 2'])))
	assert '#'+name+'()[' in result.text
	assert 'value = data["a_b"] ** 2' in result.text
	assert compile_source('#let '+name+'(body) = body\n'+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('name',sorted(INLINE_INSETS))
@pytest.mark.parametrize('casing',['lower','upper','original'])
def test_pythontex_raw_latex_inline_commands_match_module_insets(name: str, casing: str, tmp_path: Path) -> None:
	"""Verify pythontex raw latex inline commands match module insets.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	casing : str
		Test case casing supplied to this regression check.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_labels import raw
	spelling=name.lower() if casing=='lower' else name.upper() if casing=='upper' else name
	result=convert(paragraph('Standard',inset('Flex Outer',paragraph('Plain Layout','Before '+raw('\\'+spelling+'{data["a_b"] ** 2}')+' after'))))
	assert '#'+name+'()[\n`data["a_b"] ** 2`\n]' in result.text
	assert 'LyX LaTeX' not in result.text
	setup='#let Outer(body) = body\n#let '+name+'(body) = body\n'
	assert compile_source(setup+result.text,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('name',sorted(BLOCK_INSETS))
@pytest.mark.parametrize('session',[None,'session_one'])
def test_raw_pythontex_environments_keep_literal_indentation_and_sessions(name: str, session: str | None, tmp_path: Path) -> None:
	"""Verify raw pythontex environments keep literal indentation and sessions.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.
	session : str | None
		Shared document or editing session for this operation.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_labels import raw
	option='['+session+']' if session is not None else ''
	code='    first = {"values": [1, 2]}\n\n    print(first)'
	latex='\\begin{'+name.lower()+'}'+option+'\n'+code+'\n\\end{'+name.upper()+'}'
	# Native ERT stores logical lines as separate Plain Layout paragraphs.
	ert=inset('ERT','status open\n'+''.join(paragraph('Plain Layout',line.replace('\\','\\backslash\n')) for line in latex.split('\n')))
	result=convert(paragraph('Standard',ert))
	assert '#'+name+'(' in result.text and '```python\n'+code+'\n```' in result.text
	assert 'begin{' not in result.text
	if session is not None:assert '[session\\_one\n]' in result.text
	parameters='session, body' if session is not None else 'body'
	assert compile_source('#let '+name+'('+parameters+') = body\n'+result.text,tmp_path).startswith(b'%PDF')


def test_raw_pythontex_argument_balancing_and_unsupported_source_fallback() -> None:
	"""Verify raw pythontex argument balancing and unsupported source fallback."""
	from tyx.core.lyx.pythontex import parse_pythontex
	parsed=parse_pythontex(r'\PYV[session]{data["key"] + {"item": 2}["item"]}')
	assert parsed is not None and parsed.name=='PyV' and parsed.session=='session'
	assert parsed.code=='data["key"] + {"item": 2}["item"]'
	for source in (r'\pyunknown{x}',r'\pyv{missing',r'\pyv{x} trailing',r'\begin{pycode}x\end{pyblock}'):
		assert parse_pythontex(source) is None


def test_unrelated_custom_name_case_is_preserved() -> None:
	"""Verify unrelated custom name case is preserved."""
	result=convert(paragraph('Standard',inset('Flex MyCamelCase',paragraph('Plain Layout','body'))))
	assert '#MyCamelCase()[' in result.text
