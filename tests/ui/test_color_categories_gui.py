"""Categorized color settings and complete isolated, live examples."""
from __future__ import annotations
import os
import pytest
from tyx.ui.app import Application
from tyx.settings.colors import COLOR_CATEGORIES, COLOR_ROLES
from tests.ui.test_gui import app, set_document, wait_for


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def test_color_tree_groups_each_role_and_category_rows_are_not_editable(app: Application) -> None:
	"""Verify color tree groups each role and category rows are not editable.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=app.show_preferences('Colors');app.update()
	assert len(dialog.color_tree.get_children(''))==len(COLOR_CATEGORIES)
	for category,roles in COLOR_CATEGORIES.items():
		parent='category:'+category
		assert dialog.color_tree.get_children(parent)==roles
		dialog.color_tree.selection_set(parent);dialog.select_color()
		assert str(dialog.color_entry.cget('state'))=='disabled'
		dialog.default_color();dialog.choose_color()
	dialog.color_tree.selection_set('equation_background');dialog.select_color()
	assert str(dialog.color_entry.cget('state'))=='normal'


def test_larger_example_contains_all_colors_equations_and_an_inline_element(app: Application) -> None:
	"""Verify larger example contains all colors equations and an inline element.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();dialog=app.show_preferences('Colors');app.update()
	example=dialog.color_example
	shown=set(example.widget_roles)|{'gutter_foreground'}
	for foreground,background in example.tag_roles.values():shown.update(role for role in (foreground,background) if role)
	assert shown==set(COLOR_ROLES)
	assert example.text.winfo_height()>300 and example.text.winfo_width()>300
	assert set(example.equation_frames)=={'inline','display'}
	assert example.inline_element.winfo_exists() and '#note' in example.inline_element.winfo_children()[0].cget('text')
	wait_for(app,lambda: len(example.image_keys)==2)
	assert all(label.cget('image') for label in example.equation_labels.values())


def test_unsaved_colors_update_every_sample_without_changing_document(app: Application) -> None:
	"""Verify unsaved colors update every sample without changing document.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	set_document(app,'= Original\n$x$');before=app.editor_colors.copy();app.deiconify()
	dialog=app.show_preferences('Colors');example=dialog.color_example
	colors={role:f'#{number+0x112230:06x}' for number,role in enumerate(COLOR_ROLES)}
	for role,color in colors.items():dialog.color_vars[role].set(color)
	app.update()
	for role,targets in example.widget_roles.items():
		for widget,option in targets:assert str(widget.cget(option))==colors[role]
	for tag,(foreground,background) in example.tag_roles.items():
		assert example.text.tag_cget(tag,'foreground')==colors[foreground]
		if background:assert example.text.tag_cget(tag,'background')==colors[background]
	assert example.requests['inline'].background==colors['equation_background']
	assert example.requests['display'].background==colors['display_equation_background']
	assert app.editor_colors==before and app.document.text=='= Original\n$x$' and not app.document.dirty
	assert example in app.previews.auxiliary_requests
	dialog.destroy();app.update()
	assert example not in app.previews.auxiliary_requests and example.timer is None
	assert app.editor_colors==before
