"""Menu grouping, inline insertion and distinct retained action artwork."""
from __future__ import annotations
from typing import TYPE_CHECKING
from tests.ui.test_gui import app,set_document,pytestmark
from tyx.ui.menu_icons import icon_png,menu_icon
from tyx.platform.global_menu import properties

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.menus import Menu


def test_file_menu_sections_and_shortcuts(app: Application) -> None:
	"""Verify file menu sections and shortcuts.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	groups=[[]]
	for item in app.file_menu.items:
		if item['type']=='separator':groups.append([])
		else:groups[-1].append(item['label'])
	assert groups==[['New','New archive project…'],['Open…','Open Recent','Review Disk Version…','Reload from Disk'],['Import LyX…'],['Save','Save as…','Save all'],['Close tab','Exit']]
	assert app.file_menu.entrycget('New','accelerator')==app.shortcuts.label('new')
	assert app.file_menu.entrycget('Save','accelerator')==app.shortcuts.label('save')


def test_insert_submenu_uses_current_commands_and_original_cursor(app: Application) -> None:
	"""Verify insert submenu uses current commands and original cursor.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note','warning']);set_document(app,'Before after');app.deiconify();app.update()
	editor=app.editor;editor.focus_force();editor.mark_set('insert','1.7');app.update()
	app.insert_menu.tk_popup(40,40);menu=app.layout_builder.insert_command_menu;menu.postcommand()
	assert [item['label'] for item in menu.items]==['#note','#warning']
	menu.invoke(1);app.update();assert app.document.text=='Before #warning()[]after'
	app.undo();assert app.document.text=='Before after'
	app.set_inline_commands([]);menu.postcommand();assert menu.items[0]['state']=='disabled'


def test_insert_submenu_preserves_component_editor_target(app: Application) -> None:
	"""Verify insert submenu preserves component editor target.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.set_inline_commands(['note']);set_document(app,'#figure(caption:[C])[Body] <f>')
	app.open_component(app.document.index.figures[0].span);app.deiconify();app.update()
	body=app.draft.body;body.editor.focus_force();body.editor.mark_set('insert','end-1c');app.update()
	app.insert_menu.tk_popup(40,40);menu=app.layout_builder.insert_command_menu;menu.postcommand();menu.invoke(0);app.update()
	assert body.document.text=='Body#note()[]' and app.document.text=='#figure(caption:[C])[Body] <f>'


def test_main_menu_actions_have_distinct_icons_and_global_export(app: Application) -> None:
	"""Verify main menu actions have distinct icons and global export.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	seen={}
	def visit(menu: Menu) -> None:
		"""Visit the menu actions GUI.

		Parameters
		----------
		menu : Menu
			Menu receiving the generated actions or state updates.
		"""
		for item in menu.items:
			if item['type']=='separator':continue
			label=item['label'];data=icon_png(item.get('icon_label',label))
			assert data.startswith(b'\x89PNG\r\n\x1a\n')
			assert data not in seen or seen[data]==label,(label,seen.get(data))
			seen[data]=label
			assert properties(menu.export_item(item))['icon-data']==('ay',data)
			if item['type']=='cascade':visit(item['menu'])
	visit(app.menu_widget)
	assert len(seen)>40


def test_checked_items_keep_icons_and_popup_pins_evicted_images(app: Application) -> None:
	"""Verify checked items keep icons and popup pins evicted images.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	app.deiconify();app.update();app.source_mode.set(True);app.view_menu.tk_popup(40,40);app.update()
	popup=app.view_menu.surface
	assert len(popup.icon_photos)==sum(item['type']!='separator' for item in app.view_menu.items)
	first=str(popup.icon_photos[0]);count=popup.render_count
	for number in range(160):menu_icon(app,'#command'+str(number))
	assert len(app.menu_icon_images)<=128 and first in app.tk.call('image','names')
	assert popup.render_count==count


def test_rebuilt_menus_follow_remapped_clipboard_and_source_actions(app: Application) -> None:
	"""Keep displayed accelerators synchronized after shortcut changes.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	keys = {'copy': '<Alt-c>', 'cut': '<Alt-x>', 'paste': '<Alt-v>', 'select_all': '<Alt-a>', 'source': '<Alt-s>'}
	app.shortcuts.configure({**app.shortcuts.values, **keys})
	app.setup_menu()
	for label, action in (('Copy', 'copy'), ('Cut', 'cut'), ('Paste', 'paste'), ('Select all', 'select_all')):
		assert app.edit_menu.entrycget(label, 'accelerator') == app.shortcuts.label(action)
	assert app.view_menu.entrycget('Source view', 'accelerator') == app.shortcuts.label('source')
