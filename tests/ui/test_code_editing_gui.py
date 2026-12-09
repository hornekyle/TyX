"""Local code edits retain styling, detection and dependent previews."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING
if TYPE_CHECKING:
	from tyx.ui.app import Application
	import pytest
import tyx.core.document as document_module
from tyx.core.syntax import Index
from tests.ui.test_gui import app,set_document,wait_for,pytestmark


def test_code_typing_reparses_only_local_expression(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify code typing reparses only local expression.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.deiconify();app.spell_enabled.set(False)
	source='#let count = 123\n#{ let local = 12; local + 3 }\n#context text.lang\n```python\nvalue = 1\n```\n// A spelling comment\n$ #count $ <eq>\n= Heading <h>\nSee @h.'
	set_document(app,source)
	widgets=tuple(app.editor.equation_widgets)
	def unexpected(*args: Any,**kwargs: Any) -> None:
		"""Return the unexpected for the code editing GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('Full-document work during a local code edit')
	monkeypatch.setattr(document_module,'Index',unexpected)
	monkeypatch.setattr(app.editor,'_project',unexpected)
	for panel in app.navigation_panels():monkeypatch.setattr(panel,'populate',unexpected)
	for needle,offset,value,tag in [('123',1,'4','typst_command'),('local +',2,'x','typst_command'),('text.lang',2,'x','typst_command'),('value = 1',2,'x','raw_block'),('spelling comment',3,'x','comment')]:
		position=app.document.text.index(needle)+offset
		app.editor.insert(app.editor.widget_index(position),value);app.update()
		assert app.document.code_edit is not None
		assert app.document.plain_edit
		assert tag in app.editor.tag_names(app.editor.widget_index(position))
		assert tuple(app.editor.equation_widgets)==widgets
		expected=Index(app.document.text)
		for name in vars(expected):assert getattr(app.document.index,name)==getattr(expected,name)
		for offset in range(len(app.document.text)+1):
			if any(span.start<offset<span.end for span in expected.components):continue
			assert app.editor.source_offset(app.editor.widget_index(offset))==offset


def test_control_flow_and_chains_have_complete_code_style(app: Application) -> None:
	"""Verify control flow and chains have complete code style.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	for expression in ['#if true [Yes] else [No]','#while false { break }','#context text.lang','#(1,2).map(str).join()']:
		source='Before '+expression+' After'
		set_document(app,source)
		for position in range(7,7+len(expression)):
			assert 'typst_command' in app.editor.tag_names(app.editor.widget_index(position))
		assert 'typst_command' not in app.editor.tag_names(app.editor.widget_index(source.index('After')))


def test_delimiter_edits_take_full_parse_and_recover(app: Application) -> None:
	"""Verify delimiter edits take full parse and recover.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#{ let x = 12 }\nFollowing prose\n$x$')
	end=app.document.text.index('}')
	app.editor.delete(app.editor.widget_index(end),app.editor.widget_index(end+1));app.update()
	assert app.document.code_edit is None
	assert not app.document.plain_edit
	wait_for(app,lambda:app.editor.formatting.timer is None)
	assert 'typst_command' in app.editor.tag_names(app.editor.widget_index(app.document.text.index('Following')))
	app.editor.insert(app.editor.widget_index(end),'}');app.update()
	wait_for(app,lambda:app.editor.formatting.timer is None)
	assert 'typst_command' not in app.editor.tag_names(app.editor.widget_index(app.document.text.index('Following')))
	assert len(app.editor.equation_widgets)==1


def test_declaration_edits_refresh_dependent_equations_after_typing(app: Application) -> None:
	"""Verify declaration edits refresh dependent equations after typing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'#let count = 2\n$ #count $')
	widget=app.editor.equation_widgets[0]
	old_key=widget.render_request.key
	position=app.document.text.index('2')
	app.editor.replace(app.editor.widget_index(position),app.editor.widget_index(position+1),'3')
	assert app.document.code_context_edit
	wait_for(app,lambda: widget.render_request.key!=old_key)
	assert app.editor.equation_widgets[0] is widget
	wait_for(app,lambda: widget.preview_binding.populated)
	app.undo()
	wait_for(app,lambda: widget.render_request.key==old_key)
	assert app.editor.equation_widgets[0] is widget


def test_argument_field_shares_one_index_after_typing_pause(app: Application,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify argument field shares one index after typing pause.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.ui.components import arguments as widgets
	app.set_inline_commands(['note']);set_document(app,'#note(title:"Title")[Body]')
	app.open_component(app.document.index.components[0]);block=app.draft
	count=0
	original=widgets.Index
	def parse(*args: Any,**kwargs: Any) -> Index:
		"""Parse the code editing GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		Index
			Fixture or simulated result consumed by the test.
		"""
		nonlocal count
		count+=1
		return original(*args,**kwargs)
	monkeypatch.setattr(widgets,'Index',parse)
	field=block.arguments_text
	field.delete('1.0','end');field.insert('1.0','value: if true { 1 } else { 2 }, other: 3')
	app.update()
	assert count==0
	wait_for(app,lambda:count==1)
	assert 'typst_command' in field.tag_names('1.10')
	assert 'typst_command' not in field.tag_names('1.end-2c')
