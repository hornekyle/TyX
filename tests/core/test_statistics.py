"""Statistics use canonical, recursively indexed literal source."""
from __future__ import annotations
from typing import Any


from tyx.core.document import Document
from tyx.core.statistics import document_statistics, word_count
import pytest


@pytest.mark.parametrize('body', [
	'#table(columns: 2, [A], [B])',
	'// Explanation\n#table(columns: 2, [A], [B])',
	'#set text(size: 10pt)\n#table(columns: 2, [A], [B])',
	'#align(center)[#table(columns: 2, [A], [B])]',
	'#block[\n#table /* options */ (columns: 2, [A], [B])\n]',
	'#table\n(columns: 2, [A], [B])',
])
def test_table_anywhere_in_figure_body(body: Any) -> None:
	"""Verify table anywhere in figure body.

	Parameters
	----------
	body : object
		Body content or syntax node being processed.
	"""
	document = Document('#figure(caption: [Table caption])[\n' + body + '\n] <tab>')
	counts = document_statistics(document)
	assert counts['tables'] == 1 and counts['figures'] == 0
	assert counts['labels'] == 1


def test_nested_table_figure_and_standalone_table_count_separately() -> None:
	"""Verify nested table figure and standalone table count separately."""
	document = Document('#note()[#figure(caption:[Caption])[\n'
		'#set text(size:10pt)\n#table(columns:2,[A],[B])\n] <tab>]\n'
		'#figure(caption:[Other])[#image("image.png")]\n'
		'#table(columns:1,[Standalone])', inline_commands=('note',))
	counts = document_statistics(document)
	assert counts['tables'] == 2 and counts['figures'] == 1


@pytest.mark.parametrize('body', [
	'// #table(columns:2)\n#image("image.png")',
	'/* #table(columns:2) */ #image("image.png")',
	'`#table(columns:2)` #image("image.png")',
	'#let example = "#table(columns:2)"\n#image("image.png")',
	'#table.header[Header text]',
])
def test_table_examples_and_member_commands_are_not_table_objects(body: Any) -> None:
	"""Verify table examples and member commands are not table objects.

	Parameters
	----------
	body : object
		Body content or syntax node being processed.
	"""
	counts = document_statistics(Document('#figure(caption:[Caption])[' + body + ']'))
	assert counts['tables'] == 0 and counts['figures'] == 1


def test_counts_nested_elements_and_distinguishes_wrapped_tables() -> None:
	"""Verify counts nested elements and distinguishes wrapped tables."""
	source = '''= Heading <head>
Hello well-known café don't 42. $x$ <eq> See @eq and @head.
#figure(caption:[A caption $y$])[Body words.] <fig>
#figure(caption:[Data])[#table(columns:2,[A],[B])] <tab>
#figure(table(columns:2,[C],[D]), caption:[Other]) <tab2>
#note(title:"Title")[Some prose $z$]
// ignored words $math$ #table()
`raw ignored`
'''
	document = Document(source, inline_commands=('note', 'unused'))
	assert document_statistics(document) == dict(words=15, equations=3, labels=5,
		references=2, figures=1, tables=2, inline_commands={'note': 1})


def test_counts_occurrences_and_each_present_command_name() -> None:
	"""Verify counts occurrences and each present command name."""
	document = Document('$x$ <dup> $y$ <dup> @dup @dup #ref(<dup>)\n'
		'#note()[Outer #note()[Inner] #warning()[Warning]]', inline_commands=('note', 'warning', 'unused'))
	counts = document_statistics(document)
	assert counts['labels'] == 2 and counts['references'] == 3
	assert counts['inline_commands'] == {'note': 2, 'warning': 1}
	assert document_statistics(Document('')) == dict(words=0, equations=0, labels=0, references=0, figures=0, tables=0, inline_commands={})


def test_word_count_clips_to_selection_and_reuses_existing_index(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify word count clips to selection and reuses existing index.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	document = Document('One café well-known $x + y$ `raw` last word.\n// ignored\n#let x = "hidden"')
	index = document.index
	import tyx.core.document as module
	monkeypatch.setattr(module, 'Index', lambda *a, **k: (_ for _ in ()).throw(AssertionError('Reparsed source')))
	assert word_count(document) == 5
	assert word_count(document, 4, 19) == 2
	assert word_count(document, 0, 0) == 0
	assert word_count(document, len(document.text), 9999) == 0
	assert document.index is index
