"""Apply persistent, context-aware shortcuts before Tk class bindings.

Persistent, context-aware keyboard shortcuts applied before Tk class
bindings.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tkinter.ttk
	import types
	import tyx.ui.app


from tyx.settings.keybindings import ACTIONS, DEFAULTS, MODIFIERS, key_spec, validate_shortcuts, upgrade_panel_shortcuts
import tkinter as tk
from tkinter import ttk
from tyx.ui.editor.indentation import indent_widget
from tyx.ui.editor.selection_editing import paste_selection, surround_selection

# action: (description, context, default sequences separated by semicolons)


def event_spec(event: tk.Event|types.SimpleNamespace) -> tuple[int, str]:
	"""Return the event spec for the shortcuts.

	Parameters
	----------
	event : tk.Event | types.SimpleNamespace
		Event that triggered this handler; omitted for a direct call.

	Returns
	-------
	tuple[int, str]
		The event spec for the shortcuts.
	"""
	key=event.keysym;mods=event.state & (1|4|8|64)
	if key=='ISO_Left_Tab':key='Tab';mods|=1
	if key=='KP_Enter':key='Return'
	return mods,key.lower() if len(key)==1 else key


class ShortcutManager:
	def __init__(self,app: tyx.ui.app.Application) -> None:
		"""Initialize the shortcut manager.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		self.app = app; self.tag = 'TyXShortcuts'+str(id(app)); self.values = app.preferences.shortcuts.copy()
		self.enter_tag = self.tag+'Enter'
		for sequence in ('<KeyPress-KP_Enter>','<KeyRelease-KP_Enter>'):app.bind_class(self.enter_tag,sequence,self.keypad_enter)
		app.bind_class(self.tag,'<KeyPress>',self.keypress)
		app.bind_all('<Map>',lambda event:self.install(event.widget),add=True)

	def install(self,widget: tk.Toplevel|tk.Widget|tyx.ui.app.Application) -> None:
		"""Install the shortcut manager.

		Parameters
		----------
		widget : tk.Toplevel | tk.Widget | tyx.ui.app.Application
			Widget to configure, inspect or associate with the operation.
		"""
		if isinstance(widget,str):
			# Tcl-created combobox popdowns have no Python Widget wrapper.
			if self.app.tk.call('winfo','exists',widget):
				tags=self.app.tk.splitlist(self.app.tk.call('bindtags',widget))
				self.app.tk.call('bindtags',widget,(self.enter_tag,*(tag for tag in tags if tag!=self.enter_tag)))
			return
		# Native menus own Escape, arrows and Return, including grab/focus cleanup.
		if not hasattr(widget,'bindtags') or isinstance(widget,tk.Menu):return
		if isinstance(widget,(tk.Text,tk.Entry)) or widget.winfo_class()=='TEntry':
			if not getattr(widget,'_selection_paste_installed',False):
				widget.bind('<<Paste>>',lambda event:paste_selection(event.widget))
				widget._selection_paste_installed=True
		tags=tuple(tag for tag in widget.bindtags() if tag not in (self.tag,self.enter_tag))
		position=max((i+1 for i,tag in enumerate(tags) if str(tag).startswith(('LatexCompletion:','LabelCompletion:','EmojiCompletion:'))),default=0)
		widget.bindtags((self.enter_tag,*tags[:position],self.tag,*tags[position:]))

	def keypad_enter(self,event: tk.Event) -> str:
		"""Replay keypad Enter before widget, completion and Tk class bindings.

		Parameters
		----------
		event : tkinter.Event
			Tk event that triggered this callback.

		Returns
		-------
		str
			``"break"`` to suppress the original keypad event after replaying
			Return.
		"""
		if not getattr(self.app,'_closing',False) and self.app.tk.call('winfo','exists',str(event.widget)):
			kind='KeyRelease' if event.type==tk.EventType.KeyRelease else 'KeyPress'
			self.app.tk.call('event','generate',str(event.widget),f'<{kind}-Return>',
				'-state',event.state,'-when','now')
		return 'break'

	def matching(self,event: tk.Event,context: str,defaults: bool=False) -> str | None:
		"""Return the matching for the shortcut manager.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		context : str
			Source declarations or owning context available to the operation.
		defaults : bool, optional
			Fallback values used for missing configuration entries.

		Returns
		-------
		str | None
			The matching for the shortcut manager.
		"""
		spec=event_spec(event)
		for action,(_,scope,_) in ACTIONS.items():
			if scope!=context:continue
			value=DEFAULTS[action] if defaults else self.values[action]
			for sequence in value.split(';'):
				if sequence.strip() and key_spec(sequence)==spec:return action
		return None

	def contexts(self,widget: tk.Canvas|tk.Text|tkinter.ttk.Entry) -> list[str]:
		"""Return the contexts for the shortcut manager.

		Parameters
		----------
		widget : tk.Canvas | tk.Text | tkinter.ttk.Entry
			Widget to configure, inspect or associate with the operation.

		Returns
		-------
		list[str]
			The contexts for the shortcut manager.
		"""
		window=widget.winfo_toplevel()
		context=getattr(window,'shortcut_context','global' if window is self.app else 'dialog')
		if context=='menu':return []
		parent=widget
		while parent is not None:
			if getattr(parent,'shortcut_context',None)=='menu':return []
			if getattr(parent,'shortcut_context',None)=='find':context='find';break
			parent=getattr(parent,'master',None)
		contexts=[]
		if context=='prompt':contexts+=['prompt','dialog']
		elif context=='help':contexts+=['help','dialog']
		elif context=='file':contexts+=['file','dialog']
		elif context=='reference':contexts+=['reference','dialog']
		elif context=='find':contexts+=['find','global']
		elif context=='panel':contexts+=['global']
		elif context=='capture':return []
		elif window is not self.app:
			contexts+=['dialog']
			if isinstance(widget,tk.Text): contexts.append('editing')
		else:
			if context=='find':contexts.append('find')
			if isinstance(widget,tk.Text):
				contexts.append('component');contexts.append('editing')
			elif isinstance(widget,(tk.Entry,)) or widget.winfo_class() in ('TEntry','TCombobox','TSpinbox'):
				if context!='find':contexts.append('component')
				contexts.append('editing')
			contexts.append('global')
		if 'editing' not in contexts and (isinstance(widget,(tk.Text,tk.Entry)) or widget.winfo_class() in ('TEntry','TCombobox','TSpinbox')): contexts.insert(0,'editing')
		return contexts

	def keypress(self,event: tk.Event) -> str | None:
		"""Return the keypress for the shortcut manager.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The keypress for the shortcut manager.
		"""
		widget=event.widget
		for context in self.contexts(widget):
			action=self.matching(event,context)
			if action:
				if action=='find_toggle' and widget is not getattr(self.app.dock_host.panels.get('find_replace'),'tree',None): continue
				if context=='editing' and not isinstance(widget,tk.Text) and action not in ('copy','cut','paste','select_all'): continue
				if self.execute(action,widget,event) is False:continue
				return 'break'
		# A remapped shortcut must not fall through to an old Tk/widget binding.
		for context in self.contexts(widget):
			action=self.matching(event,context,defaults=True)
			if action=='find_toggle' and widget is not getattr(self.app.dock_host.panels.get('find_replace'),'tree',None): continue
			if action and (context!='editing' or isinstance(widget,tk.Text) or action in ('copy','cut','paste','select_all')):return 'break'
		if not event.state & (4|8|64) and isinstance(widget,(tk.Text,tk.Entry,ttk.Entry)):
			if surround_selection(widget,event.char,self.app.preferences.bracket_pairs):return 'break'
		return None

	def execute(self,action: str,widget: tk.Text|tkinter.ttk.Entry,event: tk.Event) -> bool:
		"""Dispatch a shortcut while preserving document and focus restrictions.

		Parameters
		----------
		action : str
			Action identifier or callback to dispatch.
		widget : tk.Text | tkinter.ttk.Entry
			Widget to configure, inspect or associate with the operation.
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		bool
			Whether this shortcut was handled in the current context.
		"""
		app=self.app
		if app.document.read_only and widget.winfo_toplevel() is app and action in ('equation','inline_equation','figure','reference','heading','table','source','find','disk_review'):return True
		if not app.active_view.typst_commands and widget.winfo_toplevel() is app and action in ('equation','inline_equation','figure','reference','source'):return True
		if action=='build' and not app.builds.can_build(app.active_view):return True
		for handler in (self._execute_application, self._execute_dialog, self._execute_clipboard, self._execute_text):
			result = handler(action, widget, event)
			if result is not None:
				return result
		return False

	def _execute_application(self, action: str, widget: tk.Text | tkinter.ttk.Entry, event: tk.Event) -> bool | None:
		"""Dispatch main-window actions through the command table.

		Parameters
		----------
		action : str
			Configured action identifier.
		widget : tk.Text or tkinter.ttk.Entry
			Focused target of the keyboard action.
		event : tk.Event
			Keyboard event supplied to context-menu handlers.

		Returns
		-------
		bool or None
			Handled status, or None when this context does not own the action.
		"""
		app = self.app
		commands={'split_horizontal':lambda:app.workspace.split('vertical'),'split_vertical':lambda:app.workspace.split('horizontal'),'disk_review':lambda:app.review_disk(app.active_tab),'disk_reload':lambda:app.reload_disk(app.active_tab),'menu':app.menu_widget.focus_first,'new':app.new,'new_archive':app.files.archives.new_project,'open':app.open,'save':app.save,'save_as':app.save_as,'save_all':app.save_all,
			'close_tab':app.close_tab,'quit':app.close,'build':app.build_document,'find':app.show_find,
			'equation':app.insert_equation,'inline_equation':lambda:app.insert_equation(False),
			'figure':lambda:app.active_session().insert_blank_figure(),'reference':app.pick_reference,
			'heading':app.active_view.insert_heading,
			'table':app.active_view.insert_table,
			'stop_build':app.builds.stop,'references_panel':lambda:app.dock_host.toggle_panel('references'),
			'outline_panel':lambda:app.dock_host.toggle_panel('outline'),'build_panel':lambda:app.dock_host.toggle_panel('build_output'),
			'archive_panel':lambda:app.dock_host.toggle_panel('archive'),
			'find_panel':lambda:app.dock_host.toggle_panel('find_replace'),
			'next_tab':lambda:app.activate_tab(app.tabs[(app.tabs.index(app.active_tab)+1)%len(app.tabs)]),
			'previous_tab':lambda:app.activate_tab(app.tabs[(app.tabs.index(app.active_tab)-1)%len(app.tabs)]),
			'source':lambda:(app.source_mode.set(not app.source_mode.get()),app.toggle_source()),
			'refresh':app.refresh_images,'spell':app.toggle_spelling,'preferences':app.show_preferences,'help':app.help,'install':app.install_application,
			'find_next':lambda:app.find_panel.step(1),'find_previous':lambda:app.find_panel.step(-1)}
		commands['statistics'] = app.show_statistics
		commands['reading_level'] = app.show_reading_level
		if action in commands:commands[action]();return True
		return None

	def _execute_dialog(self, action: str, widget: tk.Text | tkinter.ttk.Entry, event: tk.Event) -> bool | None:
		"""Dispatch help, file-dialog and find-panel actions.

		Parameters
		----------
		action : str
			Configured action identifier.
		widget : tk.Text or tkinter.ttk.Entry
			Focused target of the keyboard action.
		event : tk.Event
			Keyboard event supplied to context-menu handlers.

		Returns
		-------
		bool or None
			Handled status, or None when this context does not own the action.
		"""
		app = self.app
		if action.startswith('help_'):
			window=widget.winfo_toplevel()
			if action=='help_home':window.open_page('instructions.md')
			else:getattr(window,'back' if action=='help_back' else 'forward')()
			return True
		if action.startswith('file_'):
			dialog=widget.winfo_toplevel()
			method={'file_back':'back','file_forward':'forward','file_up':'up','file_location':'focus_path','file_refresh':'refresh','file_accept':'accept'}[action]
			if action=='file_accept' and widget is dialog.path_entry:dialog.enter_path()
			elif action=='file_accept' and widget is dialog.tree:dialog.activate()
			else:getattr(dialog,method)()
			return True
		if action=='prompt_accept':widget.winfo_toplevel().accept();return True
		if action=='dialog_close':
			window=widget.winfo_toplevel()
			getattr(window,'cancel',window.destroy)();return True
		if action=='reference_accept':widget.winfo_toplevel().accept_reference();return True
		if action=='find_all':
			(app.find_panel.go if widget is app.find_panel.tree else app.find_panel.find_all)();return True
		if action=='find_toggle':
			if widget is not app.find_panel.tree:return False
			app.find_panel.toggle_selected();return True
		if action=='find_close':app.find_panel.hide();return True
		return None

	def _execute_clipboard(self, action: str, widget: tk.Text | tkinter.ttk.Entry, event: tk.Event) -> bool | None:
		"""Apply clipboard operations to text and entry widgets.

		Parameters
		----------
		action : str
			Configured action identifier.
		widget : tk.Text or tkinter.ttk.Entry
			Focused target of the keyboard action.
		event : tk.Event
			Keyboard event supplied to context-menu handlers.

		Returns
		-------
		bool or None
			Handled status, or None when this context does not own the action.
		"""
		if action=='paste':paste_selection(widget);return True
		if action in ('copy','cut'):
			widget.event_generate({'copy':'<<Copy>>','cut':'<<Cut>>','paste':'<<Paste>>'}[action]);return True
		if action=='select_all':
			if hasattr(widget,'select_all'):widget.select_all()
			elif isinstance(widget,tk.Text):widget.tag_add('sel','1.0','end-1c')
			else:widget.selection_range(0,'end')
			return True
		return None

	def _execute_text(self, action: str, widget: tk.Text | tkinter.ttk.Entry, event: tk.Event) -> bool | None:
		"""Dispatch text navigation and embedded-component editing.

		Parameters
		----------
		action : str
			Configured action identifier.
		widget : tk.Text or tkinter.ttk.Entry
			Focused target of the keyboard action.
		event : tk.Event
			Keyboard event supplied to context-menu handlers.

		Returns
		-------
		bool or None
			Handled status, or None when this context does not own the action.
		"""
		app = self.app
		if not isinstance(widget,tk.Text) and action not in ('apply_component','cancel_component'):return False
		if action in ('indent','outdent'):indent_widget(widget,action=='outdent');return True
		if action=='editor_context':
			if not hasattr(widget,'editor_menu'):return False
			widget.editor_menu.keyboard_popup(event); return True
		if action in ('undo','redo'):
			if hasattr(widget,'editor_session'): (app.redo if action=='redo' else app.undo)()
			else:
				try:(widget.edit_redo if action=='redo' else widget.edit_undo)()
				except tk.TclError:pass
			return True
		if action in ('apply_component','cancel_component'):
			parent=widget
			while parent is not None and not getattr(parent,'editor_session',None):parent=getattr(parent,'master',None)
			session=getattr(parent,'editor_session',None)
			if session is None:return False
			draft=session.draft
			if draft is None and hasattr(session,'owner'):draft=session.owner
			if draft is None:return False
			if action=='apply_component':draft.apply()
			elif hasattr(draft,'cancel'):draft.cancel()
			else:session.cancel_equation()
			return True
		if action=='edit_component' and hasattr(widget,'edit_at_cursor'):widget.edit_at_cursor();return True
		if action in ('backspace','delete'):
			if hasattr(widget,'delete_key'):widget.delete_key(-1 if action=='backspace' else 1)
			else:
				selection=widget.tag_ranges('sel')
				if selection:widget.delete(*selection)
				elif action=='backspace':widget.delete('insert-1c','insert')
				else:widget.delete('insert','insert+1c')
			return True
		if action.endswith(('left','right')) and hasattr(widget,'move_key'):
			widget.move_key(-1 if action.endswith('left') else 1,action.startswith('select'), 'word' in action);return True
		if action in ('word_left','word_right','select_word_left','select_word_right'):
			from tyx.ui.editor.navigation import move_text_word
			move_text_word(widget,-1 if action.endswith('left') else 1,action.startswith('select'))
			return True
		if action in ('page_up','page_down','select_page_up','select_page_down','document_home','document_end','select_document_home','select_document_end'):
			if 'page_' in action: index=widget.tk.call('tk::TextScrollPages',str(widget),-1 if action.endswith('up') else 1)
			else: index='1.0' if action.endswith('home') else 'end-1c'
			widget.tk.call('tk::TextKeySelect' if action.startswith('select_') else 'tk::TextSetCursor',str(widget),index)
			return True
		virtual={'left':'PrevChar','right':'NextChar','word_left':'PrevWord','word_right':'NextWord',
			'select_left':'SelectPrevChar','select_right':'SelectNextChar','select_word_left':'SelectPrevWord','select_word_right':'SelectNextWord',
			'up':'PrevLine','down':'NextLine','select_up':'SelectPrevLine','select_down':'SelectNextLine',
			'home':'LineStart','end':'LineEnd','select_home':'SelectLineStart','select_end':'SelectLineEnd'}
		if action in virtual:widget.event_generate('<<'+virtual[action]+'>>');return True
		return False

	def configure(self,values: dict[str, str]) -> None:
		"""Configure the shortcut manager.

		Parameters
		----------
		values : dict[str, str]
			Values supplied for validation, lookup or assignment.
		"""
		self.values=validate_shortcuts(values)

	def label(self,action: str) -> str:
		"""Return the label for the shortcut manager.

		Parameters
		----------
		action : str
			Action identifier or callback to dispatch.

		Returns
		-------
		str
			The label for the shortcut manager.
		"""
		return self.values.get(action,'').split(';')[0].strip('<>').replace('Control-','Ctrl+').replace('Shift-','Shift+').replace('Alt-','Alt+')


__all__ = ['ACTIONS', 'DEFAULTS', 'MODIFIERS', 'ShortcutManager', 'event_spec', 'indent_widget', 'key_spec', 'upgrade_panel_shortcuts', 'validate_shortcuts']
