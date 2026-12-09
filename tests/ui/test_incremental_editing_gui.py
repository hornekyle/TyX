"""Verify local typing preserves folding, references and spelling.

Ordinary typing stays local while folding, references, and spelling stay
correct.
"""
from __future__ import annotations
from typing import Any, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest


from tests.ui.test_gui import app, set_document, wait_for, pytestmark
import tyx.core.document as document_module


def test_plain_typing_skips_full_parser_projection_and_tree_rebuild(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify plain typing skips full parser projection and tree rebuild.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify(); app.spell_enabled.set(False)
	set_document(app, 'Before prose $x$ after.\n= Heading <h>\nSee @h.\n')
	widgets = tuple(app.editor.equation_widgets)
	def unexpected(*args: Any, **kwargs: Any) -> None:
		"""Return the unexpected for the incremental editing GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Full-document work during ordinary typing')
	monkeypatch.setattr(document_module, 'Index', unexpected)
	monkeypatch.setattr(app.editor, '_project', unexpected)
	for panel in app.navigation_panels(): monkeypatch.setattr(panel, 'populate', unexpected)
	app.editor.insert(app.editor.widget_index(4), 'new')
	app.update()
	assert app.document.text.startswith('Befonewre prose')
	assert tuple(app.editor.equation_widgets) == widgets
	heading = app.document.index.headings[0]
	location = next(location for location in app.dock_host.panels['outline'].locations.values() if location.span is not None)
	assert location.span == heading
	for position in [0, 3, 12, app.document.text.index('after'), len(app.document.text)]:
		assert app.editor.source_offset(app.editor.widget_index(position)) == position


def test_spelling_extracts_only_changed_words_and_keeps_other_underlines(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify spelling extracts only changed words and keeps other underlines.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_language = 'en_US'
	batches = []
	def check(language: str, words: Iterable[str], cancel: Any | None=None) -> Any:
		"""Check the condition required by the enclosing regression case.

		Parameters
		----------
		language : str
			Language or dictionary identifier for the requested operation.
		words : Iterable[str]
			Test case words supplied to this regression check.
		cancel : object | None, optional
			Test case cancel supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		batches.append(set(words))
		return {word: ['fixed'] for word in words if word.startswith('typo')}
	monkeypatch.setattr(app.spell_service, 'check', check)
	set_document(app, 'typoFirst untouched\nsecond line\ntypoLast untouched\n')
	overlay = app.editor.spelling
	wait_for(app, lambda: len(overlay.mistakes) == 2)
	wait_for(app, lambda: len(overlay.canvases) == 2)
	last_canvas = overlay.canvases[-1]
	app.editor.insert('2.7', 'edited ')
	wait_for(app, lambda: len(batches) == 2)
	wait_for(app, lambda: overlay.future is None)
	assert batches[-1] == {'edited'}
	assert [item[2] for item in overlay.mistakes] == ['typoFirst', 'typoLast']
	assert last_canvas in overlay.canvases
	app.editor.insert('2.0', '\n')
	wait_for(app, lambda: overlay.future is None and overlay.pending_ranges == [])
	assert len(batches)==2


def test_syntax_change_expands_spell_region_and_removes_stale_results(app: Application, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify syntax change expands spell region and removes stale results.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_language = 'en_US'
	def check(language: str, words: Iterable[str], cancel: Any | None=None) -> Any:
		"""Check the condition required by the enclosing regression case.

		Parameters
		----------
		language : str
			Language or dictionary identifier for the requested operation.
		words : Iterable[str]
			Test case words supplied to this regression check.
		cancel : object | None, optional
			Test case cancel supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		return {word: [] for word in words if word.startswith('typo')}
	monkeypatch.setattr(app.spell_service, 'check', check)
	set_document(app, 'typoFirst\ntypoSecond\n')
	overlay = app.editor.spelling
	wait_for(app, lambda: len(overlay.mistakes) == 2)
	app.editor.insert('1.0', '$')
	wait_for(app, lambda: overlay.future is None and overlay.pending_ranges == [])
	assert not overlay.mistakes
	app.editor.delete('1.0', '1.1')
	wait_for(app, lambda: len(overlay.mistakes) == 2)


def test_mapping_stays_correct_after_unicode_and_structure_changes(app: Application) -> None:
	"""Verify mapping stays correct after unicode and structure changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.spell_enabled.set(False)
	set_document(app, 'α plain $x$ after\n- list content\n')
	for value in ['word', 'Greekα', ' ', 'next']:
		position = 4
		app.editor.insert(app.editor.widget_index(position), value)
		for span in app.document.index.components:
			assert app.editor.source_offset(app.editor.widget_index(span.start)) == span.start
	app.editor.insert('1.0', '#strong[')
	app.editor.insert('end-1c', ']')
	assert app.editor.get('1.0', 'end-1c').startswith('#strong[')
	app.undo();app.undo()
	assert app.document.text.startswith('α ')



def test_newlines_keep_projection_and_navigation_incremental(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify newlines keep projection and navigation incremental.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_enabled.set(False)
	source='Before prose $x$ after.\n= Heading <h>\nSee @h.\nLast paragraph words.\n'
	set_document(app,source)
	widgets=tuple(app.editor.equation_widgets)
	def unexpected(*args: Any,**kwargs: Any) -> None:
		"""Return the unexpected for the incremental editing GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Full-document work during a prose line split')
	monkeypatch.setattr(document_module,'Index',unexpected)
	monkeypatch.setattr(app.editor,'_project',unexpected)
	for panel in app.navigation_panels():monkeypatch.setattr(panel,'populate',unexpected)
	for position in [4,0,0,len(app.document.text),len(app.document.text)]:
		app.editor.insert(app.editor.widget_index(position),'\n')
		app.update()
		assert app.document.plain_edit
		assert tuple(app.editor.equation_widgets)==widgets
		for offset in range(len(app.document.text)+1):
			if any(span.start<offset<span.end for span in app.document.index.components):continue
			assert app.editor.source_offset(app.editor.widget_index(offset))==offset
		heading=app.document.index.headings[0]
		location=next(item for item in app.dock_host.panels['outline'].locations.values() if item.span is not None)
		assert location.span==heading
		panel=app.dock_host.panels['references']
		for row,location in panel.locations.items():
			if '/ref' in row:
				line=app.document.text.count('\n',0,location.span.start)+1
				assert f':{line}:' in panel.tree.item(row,'text')


def test_fast_line_and_column_mapping_with_multiline_folded_components(app: Application) -> None:
	"""Verify fast line and column mapping with multiline folded components.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.spell_enabled.set(False)
	source='α 😀 Before\n$x +\n y$ between #figure(caption:[Caption])[\nBody\n] <f> after\n- List words\nEnd prose'
	set_document(app,source)
	for source_mode in [False,True,False]:
		app.source_mode.set(source_mode);app.toggle_source();app.update()
		components=[] if source_mode else app.document.index.components
		for offset in range(len(source)+1):
			if any(span.start<offset<span.end for span in components):continue
			assert app.editor.source_offset(app.editor.widget_index(offset))==offset
		position=2
		app.editor.insert(app.editor.widget_index(position),'\n')
		source=app.document.text
		for offset in range(len(source)+1):
			components=[] if source_mode else app.document.index.components
			if any(span.start<offset<span.end for span in components):continue
			assert app.editor.source_offset(app.editor.widget_index(offset))==offset


def test_newline_updates_folded_and_source_split_views_without_rebuilding(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify newline updates folded and source split views without rebuilding.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'Before $x$ after\nTail prose\n')
	first=app.active_view
	app.workspace.split('horizontal');second=app.active_view
	second.source_mode.set(True);second.toggle_source();app.update()
	first.editor.mark_set('insert','2.4')
	cursor=first.editor.source_offset('insert')
	widget=first.editor.equation_widgets[0]
	def unexpected(*args: Any,**kwargs: Any) -> None:
		"""Return the unexpected for the incremental editing GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Full projection during a split-view prose newline')
	for view in (first,second):monkeypatch.setattr(view.editor,'_project',unexpected)
	second.editor.insert('1.2','\n');app.update()
	assert first.editor.equation_widgets[0] is widget
	assert first.editor.source_offset('insert')==cursor+1
	for view in (first,second):
		for offset in range(len(app.document.text)+1):
			if not view.source_mode.get() and any(span.start<offset<span.end for span in app.document.index.components):continue
			assert view.editor.source_offset(view.editor.widget_index(offset))==offset


def test_enter_at_list_line_end_preserves_spacers_and_wrapping(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify enter at list line end preserves spacers and wrapping.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'- Bullet words\n+ Numbered words\n/ Term: Definition words\n')
	def unexpected(*args: Any,**kwargs: Any) -> None:
		"""Return the unexpected for the incremental editing GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Full projection after Enter at the end of a list item')
	monkeypatch.setattr(app.editor,'_project',unexpected)
	for identifier in ['- Bullet','+ Numbered','/ Term:']:
		start=app.document.text.index(identifier)
		end=app.document.text.find('\n',start)
		item=next(item for item in app.document.index.list_items if item.marker.start==start)
		separator=item.term.end+1 if item.term else item.marker.end
		image=app.editor.image_cget(app.editor.widget_index(separator),'image')
		app.editor.insert(app.editor.widget_index(end),'\n');app.update()
		assert app.document.plain_edit
		assert app.editor.image_cget(app.editor.widget_index(separator),'image')==image
		assert app.editor.get('1.0','end-1c')==app.document.text
		for offset in range(len(app.document.text)+1):
			assert app.editor.source_offset(app.editor.widget_index(offset))==offset
		margin_tags=[tag for tag in app.editor.tag_names(app.editor.widget_index(start)) if tag.startswith('list_wrap_')]
		assert margin_tags
		from tyx.ui.editor.tabulation import tab_metrics
		assert float(app.editor.tag_cget(margin_tags[-1],'lmargin2'))==tab_metrics(app.editor)[0]
		app.editor.insert(app.editor.widget_index(end+1),'Ordinary paragraph')
		assert not any(tag.startswith('list_wrap_') for tag in app.editor.tag_names(app.editor.widget_index(end+1)))
