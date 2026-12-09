"""Configured argument/body calls and lossless source transactions."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import pytest

from tyx.core.commands import command_at, normalize_commands, validate_arguments
from tyx.core.document import Document
from tyx.core.syntax import Index
from tyx.settings.preferences import Preferences


def test_configured_names_and_persistent_settings(tmp_path: Path) -> None:
	"""Verify configured names and persistent settings.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	assert normalize_commands(['#note', 'warning-box', 'note', 'clues.question']) == ('note', 'warning-box', 'clues.question')
	for names in (['let'], ['figure'], ['bad name'], ['2bad'], ['##bad'], 'note', [None]):
		with pytest.raises(ValueError):
			normalize_commands(names)
	prefs = Preferences(tmp_path/'settings.json')
	assert prefs.inline_commands == ()
	prefs.save(inline_commands=['note', '#warning-box'])
	prefs.save('icons', '#ffffff')
	assert Preferences(prefs.path).inline_commands == ('note', 'warning-box')
	(prefs.path.parent/'inline-commands.json').write_text('{"inline_commands": ["bad name"]}')
	assert Preferences(prefs.path).inline_commands == ()


@pytest.mark.parametrize('arguments', [
	'title: variable', 'title: [*Content*]',
	'1, title: "Text", fill: blue, values: (1, 2),',
	'options: (width: 20pt, color: rgb("333333")), make: x => { x+1 }',
	'caption: [A "quotation and an unmatched parenthesis (], formula: $x^2$',
	'target: <eq>, text: "A ) ] bracket and \\"quote\\""',
])
def test_arbitrary_argument_lists(arguments: Any) -> None:
	"""Verify arbitrary argument lists.

	Parameters
	----------
	arguments : object
		Arguments supplied to the command or component.
	"""
	source = '#note('+arguments+')[Body $y$] <note>'
	index = Index(source, ('note',))
	command = index.custom_commands[0]
	assert command.arguments_value == arguments
	assert source[command.arguments.start:command.arguments.end] == arguments
	assert source[command.body.start:command.body.end] == 'Body $y$'
	assert index.components == [command.span]
	assert command.label.name == 'note'
	assert not Index(source).custom_commands


def test_multiline_nested_commands_and_arguments_references() -> None:
	"""Verify multiline nested commands and arguments references."""
	source = '''#note /*before*/ (
  title: compute("Title"), // retained
  target: <inner>, content: [Argument text with a "quote ( and @inner],
)[
  #note[Inner body] <inner>
  #figure(caption:[Caption $x$])[#rect()] <fig>
] <outer>'''
	index = Index(source, ('note',))
	assert len(index.custom_commands) == 2
	assert len(index.figures) == 1 and len(index.all_equations) == 1
	assert len(index.components) == 1
	assert {label.name for label in index.labels} == {'inner','fig','outer'}
	assert len([ref for ref in index.references if ref.name=='inner']) == 2


@pytest.mark.parametrize('source', ['#note[Body]', '#note /*trivia*/ \n [Body]', '#note()[Body]', '#note(  \n )[Body]'])
def test_no_arguments_and_empty_groups(source: str) -> None:
	"""Verify no arguments and empty groups.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	"""
	command = command_at(source, 0, ('note',))
	assert command is not None
	doc = Document(source, inline_commands=('note',))
	doc.edit_command(command, '', 'Body', '')
	assert '(' not in doc.text and ')' not in doc.text
	assert doc.index.custom_commands[0].argument_group is None


@pytest.mark.parametrize('source', [
	'#note(title: "x")[broken', '#note(title: "broken)[body]',
	'#note(value: (1, 2])[body]', '#note(value: { 1 + 2 ))[body]',
	'#note(value: 1 /* unclosed)[body]',
	'// #note(a: 1)[Body]', '`#note(a: 1)[Body]`',
])
def test_malformed_or_opaque_calls_stay_source(source: str) -> None:
	"""Verify malformed or opaque calls stay source.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	"""
	assert not Index(source, ('note',)).custom_commands


def test_raw_argument_edits_preserve_source_and_undo() -> None:
	"""Verify raw argument edits preserve source and undo."""
	source = '#note /*a*/ (\n\t1, title : "A \\u{3b1} title",\n) /*b*/ [\n\tBody\n] <box>\nSee @box'
	doc = Document(source, inline_commands=('note',))
	command = doc.index.custom_commands[0]
	body = doc.text[command.body.start:command.body.end]
	doc.edit_command(command, command.arguments_value, body, 'box')
	assert doc.text == source and not doc.undo_stack
	arguments = '\n\t2, title: compute("New"), fill: blue,\n'
	doc.edit_command(command, arguments, body, 'renamed')
	assert '(\n\t2, title: compute("New"), fill: blue,\n) /*b*/' in doc.text
	assert doc.text.endswith('] <renamed>\nSee @renamed')
	doc.undo(0)
	assert doc.text == source
	doc.redo(0)
	assert doc.index.custom_commands[0].arguments_value == arguments


def test_add_and_clear_arguments_preserves_surrounding_trivia() -> None:
	"""Verify add and clear arguments preserves surrounding trivia."""
	source = '#note /* keep */ [Body] <box>'
	doc = Document(source, inline_commands=('note',))
	doc.edit_command(doc.index.custom_commands[0], '1, title: "Text"', 'Body', 'box')
	assert doc.text == '#note(1, title: "Text") /* keep */ [Body] <box>'
	doc.edit_command(doc.index.custom_commands[0], ' \n\t ', 'Body', 'box')
	assert doc.text == source
	source = '#note /*before*/ (a:1) /*after*/ [Body]'
	doc = Document(source, inline_commands=('note',))
	doc.edit_command(doc.index.custom_commands[0], '', 'Body', '')
	assert doc.text == '#note /*before*/  /*after*/ [Body]'


def test_recursive_renames_update_argument_labels_but_not_strings() -> None:
	"""Verify recursive renames update argument labels but not strings."""
	source = '#note(target:<inner>, title:"@inner and <inner> stay literal")[#note[Body] <inner> See @inner] <outer>\n#ref(<inner>)'
	doc = Document(source, inline_commands=('note',))
	outer = doc.index.custom_commands[0]
	body = doc.fragment(outer.body, transparent_indent=True)
	body.edit_command(body.index.custom_commands[0], 'title: "Edited"', 'Changed', 'renamed')
	assert doc.text == source
	doc.edit_command(outer, outer.arguments_value, body.serialized_text, 'outer', body.pending_renames)
	assert 'target:<renamed>' in doc.text and 'See @renamed' in doc.text
	assert doc.text.endswith('#ref(<renamed>)')
	assert 'title:"@inner and <inner> stay literal"' in doc.text
	doc.undo(0)
	assert doc.text == source


@pytest.mark.parametrize('arguments', ['x: (1,2]', 'title: "unclosed', 'x: 1) [unwanted]', 'value: 1 // swallowed close'])
def test_invalid_arguments_do_not_apply(arguments: Any) -> None:
	"""Verify invalid arguments do not apply.

	Parameters
	----------
	arguments : object
		Arguments supplied to the command or component.
	"""
	source = '#note(title:"Original")[Body]'
	doc = Document(source, inline_commands=('note',))
	with pytest.raises(ValueError):
		doc.edit_command(doc.index.custom_commands[0], arguments, 'Body', '')
	assert doc.text == source


def test_arguments_round_trip_compile_with_native_typst(tmp_path: Path) -> None:
	"""Verify arguments round trip compile with native Typst.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tyx.services.compilation import compile_source
	prefix = '#let note(level: 1, title: "", body) = [#level #title #body]\n'
	doc = Document(prefix+'#note(level: 2, title: str(3))[Body]', inline_commands=('note',))
	command = doc.index.custom_commands[0]
	doc.edit_command(command, 'level: 4, title: "A \\"quote\\""', 'Changed', '')
	assert compile_source(doc.text, str(tmp_path)).startswith(b'%PDF')
	doc.edit_command(doc.index.custom_commands[0], '', 'Changed', '')
	assert '#note[Changed]' in doc.text
	assert compile_source(doc.text, str(tmp_path)).startswith(b'%PDF')
