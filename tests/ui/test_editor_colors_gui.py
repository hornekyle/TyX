"""Verify live palette updates preserve document views.

References and shared editor colors update without replacing document
views.
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.ui.app import Application
	from tyx.ui.editor.text import WritingText


from tkinter import font
from tests.ui.test_gui import app, set_document, wait_for, pytestmark
from tyx.settings.preferences import Preferences
from tyx.services.rendering import Request, render_equation
from PIL import Image
from io import BytesIO


def test_reference_tokens_share_the_label_tag_in_main_and_nested_editors(app: Application) -> None:
	"""Verify reference tokens share the label tag in main and nested editors.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'Label <target> and @target.\n#figure(caption: [Caption @target])[Body @target] <fig>\n')
	def tokens(editor: WritingText) -> Any:
		"""Return the tokens for the editor colors GUI.

		Parameters
		----------
		editor : WritingText
			Text editor that owns the source-to-display projection.

		Returns
		-------
		object
			The tokens for the editor colors GUI.
		"""
		ranges=editor.tag_ranges('typst_label')
		return [editor.get(a,b) for a,b in zip(ranges[::2],ranges[1::2])]
	assert tokens(app.editor)==['<target>','@target']
	assert app.editor.tag_cget('typst_label','foreground')=='#9467bd'
	assert font.Font(root=app,font=app.editor.tag_cget('typst_label','font')).actual()['weight']=='bold'
	app.open_component(app.document.index.figures[0].span)
	assert '@target' in tokens(app.draft.caption.editor)
	assert '@target' in tokens(app.draft.body.editor)


def test_colors_apply_to_existing_nested_widgets_and_reload(app: Application) -> None:
	"""Verify colors apply to existing nested widgets and reload.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.spell_enabled.set(False)
	set_document(app,'= Heading\n- Item\n#figure(caption: [Caption @fig])[Body @fig] <fig>\n$ x $\n')
	block=app.editor.figure_widgets[0]
	wait_for(app,lambda:all(card.populated for session in app.render_sessions() for card in session.preview_bindings))
	original_equation=app.editor.equation_widgets[0]
	image=str(original_equation.preview_binding.widget.cget('image'))
	dialog=app.show_preferences('Colors')
	assert 'Colors' in dialog.pages
	changes={'background':'#202020','foreground':'#ededed','commands':'#ff4422','labels':'#bb66dd','headings':'#ffaa66','lists':'#77cc77','cursor':'#ffee00','selection_background':'#445577','selection_foreground':'#ffffff','folded_background':'#303030','folded_foreground':'#dddddd','folded_border':'#8899aa','folded_indicator':'#aaaaaa','gutter_background':'#181818','gutter_foreground':'#bbbbbb','spelling':'#ff7777'}
	for key,value in changes.items():dialog.color_vars[key].set(value)
	assert dialog.apply(True)
	assert app.editor.equation_widgets[0] is original_equation
	assert str(original_equation.preview_binding.widget.cget('image'))==image
	assert app.editor.figure_widgets[0] is block
	assert block.cget('background')=='#303030'
	assert block.cget('highlightbackground')=='#8899aa'
	assert block.divider.itemcget('divider','fill')=='#8899aa'
	assert block.upper.editor.cget('foreground')=='#dddddd'
	assert block.upper.editor.tag_cget('typst_label','foreground')=='#bb66dd'
	assert app.editor.cget('insertbackground')=='#ffee00'
	assert app.editor.tag_cget('heading','foreground')=='#ffaa66'
	assert app.gutter.cget('background')=='#181818'
	app.open_component(app.document.index.figures[0].span)
	assert app.draft.body.editor.cget('background')=='#202020'
	assert app.draft.body.editor.tag_cget('typst_label','foreground')=='#bb66dd'
	assert app.draft.label.get()=='fig'
	loaded=Preferences(app.preferences.path)
	assert all(loaded.editor_colors[key]==value for key,value in changes.items())


def test_equation_palette_changes_rendering_and_cache_identity(tmp_path: Path) -> None:
	"""Verify equation palette changes rendering and cache identity.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	first=Request('$ x $',root=str(tmp_path))
	request=Request('$ x $',root=str(tmp_path),foreground='#ffffff',background='#112233')
	assert first.key!=request.key
	result=render_equation(request)
	assert not result.error,result.error
	with Image.open(BytesIO(result.png)) as image:
		assert image.convert('RGB').getpixel((0,0))==(17,34,51)


def test_invalid_colors_keep_dialog_open_and_current_colors_unchanged(app: Application) -> None:
	"""Verify invalid colors keep dialog open and current colors unchanged.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Colors')
	before=app.editor_colors.copy()
	dialog.color_vars['commands'].set('bad value')
	assert not dialog.apply()
	assert app.editor_colors==before
	dialog.default_colors()
	assert dialog.apply(True)


def test_restoring_defaults_applies_the_shared_parchment_palette(app: Application) -> None:
	"""Verify restoring defaults applies the shared parchment palette.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	from tyx.settings.colors import DEFAULT_COLORS
	from tyx.settings.color_sequence import PALETTE_VARIANTS
	dialog=app.show_preferences('Colors')
	for variable in dialog.color_vars.values():variable.set('#123456')
	dialog.default_colors()
	assert {role:variable.get() for role,variable in dialog.color_vars.items()}==DEFAULT_COLORS
	assert dialog.apply(True)
	assert app.editor.cget('background')==PALETTE_VARIANTS['Parchment'][1]
	assert app.editor.cget('highlightbackground')==app.editor.cget('highlightcolor')==PALETTE_VARIANTS['Parchment'][2]
	assert Preferences(app.preferences.path).editor_colors==DEFAULT_COLORS
