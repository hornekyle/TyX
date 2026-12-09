from __future__ import annotations
from typing import Any


import pytest

from tyx.core.document import Document
from tyx.core.figures import figure_at
from tyx.core.syntax import Index


def test_caption_first_figure_multiline_and_recursive_index() -> None:
	"""Verify caption first figure multiline and recursive index."""
	source = '#figure(\n caption: [Caption $x$ and "a quote],\n)\n[\n #figure(caption: [Inner])[#image("a[1].png")] <inner>\n]\n<outer>'
	index = Index(source)
	assert len(index.figures) == 2
	assert [c.kind for c in index.components] == ['figure']
	assert [label.name for label in index.labels] == ['inner', 'outer']
	outer = index.figures[0]
	assert source[outer.caption.start:outer.caption.end] == 'Caption $x$ and "a quote'
	assert Index(source[outer.caption.start:outer.caption.end]).components[0].kind == 'equation'
	assert Index(source[outer.body.start:outer.body.end]).components[0].kind == 'figure'


def test_preserve_figure_wrapper_and_update_references_in_one_undo() -> None:
	"""Verify preserve figure wrapper and update references in one undo."""
	source = 'Before @old\n#figure(\n  caption: [Old caption], // keep\n)\n[\n#image("x.png")\n]\n<old>\nAfter #ref(<old>)'
	doc = Document(source)
	figure = doc.index.figures[0]
	doc.edit_figure(figure, 'New caption', '\n#image("y.png")\n', 'new')
	assert doc.text == source.replace('Old caption', 'New caption').replace('x.png', 'y.png').replace('@old', '@new').replace('<old>', '<new>')
	assert len(doc.undo_stack) == 1
	doc.undo(0)
	assert doc.text == source
	doc.redo(0)
	assert '<new>' in doc.text


def test_fragment_context_and_nested_rename_propagation() -> None:
	"""Verify fragment context and nested rename propagation."""
	source = '#let mass = 2\n#figure(caption: [See @inner])[#figure(caption: [Inner])[body] <inner>] <outer>\nSee @inner'
	doc = Document(source)
	outer = doc.index.figures[0]
	body = doc.fragment(outer.body)
	assert '#let mass = 2' in body.context_before(0)
	body.edit_figure(body.index.figures[0], 'Changed', 'body', 'renamed')
	assert doc.text == source
	assert body.pending_renames == {'inner': 'renamed'}
	doc.edit_figure(outer, 'See @inner', body.text, 'outer', body.pending_renames)
	assert doc.text.count('@renamed') == 2
	assert '<renamed>' in doc.text
	doc.undo(0)
	assert doc.text == source


def test_fragment_undo_restores_staged_rename_map() -> None:
	"""Verify fragment undo restores staged rename map."""
	doc = Document('#figure(caption: [A])[#figure(caption: [B])[body] <inner>] <outer>')
	body = doc.fragment(doc.index.figures[0].body)
	body.edit_figure(body.index.figures[0], 'B', 'body', 'changed')
	body.undo(0)
	assert body.pending_renames == {}
	body.redo(0)
	assert body.pending_renames == {'inner': 'changed'}


def test_incomplete_and_other_figure_forms_stay_source() -> None:
	"""Verify incomplete and other figure forms stay source."""
	for source in ('#figure(caption: [broken)[body] <f>', '#figure([body], caption: [caption]) <f>'):
		assert figure_at(source, 0) is None
		assert not Index(source).figures


def test_invalid_structure_or_duplicate_label_is_atomic() -> None:
	"""Verify invalid structure or duplicate label is atomic."""
	source = '#figure(caption: [C])[Body] <fig>\n$x$ <used>'
	doc = Document(source)
	for caption, name in (('bad ] bracket', 'fig'), ('Good', 'used'), ('Good', 'bad name')):
		with pytest.raises(ValueError):
			doc.edit_figure(doc.index.figures[0], caption, 'Body', name)
		assert doc.text == source
		assert doc.undo_stack == []


def test_folding_components_inside_generic_command_content() -> None:
	"""Verify folding components inside generic command content."""
	source = '#align(center)[Text $x$ #figure(caption: [Inner $y$])[#rect()] <fig>]'
	index = Index(source)
	assert [span.kind for span in index.components] == ['equation', 'figure']
	assert len(index.all_equations) == 2
	assert len(index.components) == 2  # The inner caption equation stays under its figure.


@pytest.mark.parametrize('arguments',[
	'caption: [Caption], placement: top, kind: image',
	'placement: top, caption: [Caption], kind: image',
	'placement: top, kind: image, caption: [Caption]',
	'caption: [Caption], supplement: [A, B], numbering: "1,2", gap: calc.max(1pt, 2pt)',
	'kind: image, // preserve comments, commas\n caption: [Caption], /* nested /* comment */ */ placement: top,',
	'caption: [Caption], supplement: $a,b$',
])
def test_other_figure_arguments_and_noop_source_preservation(arguments: Any) -> None:
	"""Verify other figure arguments and noop source preservation.

	Parameters
	----------
	arguments : object
		Arguments supplied to the command or component.
	"""
	source = '#figure('+arguments+')[Body] <f>'
	doc = Document(source)
	figure = doc.index.figures[0]
	assert source[figure.caption.start:figure.caption.end]=='Caption'
	assert 'caption:' not in figure.arguments_value
	doc.edit_figure(figure,'Caption','Body','f',arguments=figure.arguments_value)
	assert doc.text==source
	doc.edit_figure(doc.index.figures[0],'Changed','Body','f',arguments=figure.arguments_value)
	assert doc.text==source.replace('[Caption]','[Changed]')


def test_change_and_clear_other_arguments_atomically() -> None:
	"""Verify change and clear other arguments atomically."""
	source = '#figure(kind: image, caption: [Caption], placement: top)[Body] <old>\n@old'
	doc = Document(source)
	figure = doc.index.figures[0]
	doc.edit_figure(figure,'New','Changed','new',arguments='kind: table, placement: bottom, numbering: "1"')
	figure = doc.index.figures[0]
	assert doc.text.index('kind: table')<doc.text.index('caption: [New]')<doc.text.index('placement: bottom')
	assert 'numbering: "1"' in figure.arguments_value and '@new' in doc.text
	assert len(doc.undo_stack)==1
	doc.undo(0);assert doc.text==source
	doc.redo(0)
	doc.edit_figure(doc.index.figures[0],'New','Changed','new',arguments='')
	assert doc.index.figures[0].arguments_value.strip()==''
	assert 'caption: [New]' in doc.text and 'placement:' not in doc.text


def test_argument_references_are_indexed_renamed_and_mapped() -> None:
	"""Verify argument references are indexed renamed and mapped."""
	source = '#figure(supplement: [See @old], caption: [Caption @old], kind: <old>)[Body @old] <old>'
	doc = Document(source)
	figure = doc.index.figures[0]
	assert len(doc.index.references)==4
	for ref in doc.index.references:
		if ref.start<figure.caption_argument.start or ref.start>=figure.caption_argument.end and ref.end<=figure.arguments.end:
			offset = figure.argument_offset(ref.start)
			assert figure.arguments_value[offset:offset+ref.end-ref.start]==source[ref.start:ref.end]
	doc.edit_figure(figure,'Caption @old','Body @old','new',arguments='supplement: [See @old], kind: <old>, placement: top')
	assert [ref.name for ref in doc.index.references]==['new']*4


@pytest.mark.parametrize('arguments',['placement: (top','caption: [Duplicate]','kind: image,, placement: top'])
def test_invalid_other_argument_changes_do_not_mutate_source(arguments: Any) -> None:
	"""Verify invalid other argument changes do not mutate source.

	Parameters
	----------
	arguments : object
		Arguments supplied to the command or component.
	"""
	doc = Document('#figure(caption: [Caption])[Body] <f>')
	before = doc.text
	with pytest.raises(ValueError):
		doc.edit_figure(doc.index.figures[0],'Caption','Body','f',arguments=arguments)
	assert doc.text==before and not doc.undo_stack


def test_other_argument_line_comments_and_empty_fields_compile() -> None:
	"""Verify other argument line comments and empty fields compile."""
	from tyx.services.compilation import compile_source
	doc = Document('#figure(placement: top, caption: [Caption])[Body]')
	for arguments in ('placement: bottom // comment', '', 'kind: image, numbering: "1",'):
		doc.edit_figure(doc.index.figures[0],'Caption','Body','',arguments=arguments)
		assert compile_source(doc.text,'.').startswith(b'%PDF')


def test_figure_recognition_uses_absolute_offsets_without_suffix_copies() -> None:
	"""Verify figure recognition uses absolute offsets without suffix copies."""
	from tyx.core.figures import figure_at
	from tyx.core.code_boundaries import expression_end
	class Source(str):
		def __getitem__(self, key: int | slice) -> str:
			"""Return the value associated with the requested index or key.

			Parameters
			----------
			key : int | slice
				Key identifying the requested item or cached result.

			Returns
			-------
			str
				The value associated with the requested index or key.
			"""
			if isinstance(key,slice) and key.stop is None:raise AssertionError('Copied the document suffix')
			return super().__getitem__(key)
	source=Source('Prefix #figure(caption: [Caption], kind: "image")[Body]\n'+'Plain text. '*1000)
	figure=figure_at(source,7)
	assert figure is not None and source[figure.caption.start:figure.caption.end]=='Caption'
	assert expression_end(Source('Text 12.5pt followed by prose'),5)==11
