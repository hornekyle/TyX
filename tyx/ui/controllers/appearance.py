"""Apply appearance preferences, zoom and editor presentation."""
from __future__ import annotations
from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import types
	import tyx.ui.components.body_preview
	import tyx.ui.panels.docking
	import tyx.ui.controllers.external_files
	import tyx.ui.components.folded
	import tyx.ui.dialogs.help
	import tyx.ui.menus
	import tyx.ui.dialogs.preferences
	import tyx.core.project
	import tyx.services.rendering
	import tyx.application.startup
	import tyx.core.syntax


import tkinter as tk
from tkinter import ttk
from tyx.ui.dialogs.prompts import colorchooser


from tyx.ui.editor.text import WritingText
from tyx.ui.editor.tabulation import apply_tabs
from tyx.ui.editor.highlighting import refresh_command_font
from tyx.settings.preferences import Preferences
from tyx.settings.zoom import ZOOM_STEP, normalize_zoom
from tyx.ui.workspace.view import DocumentTab
from tyx.ui.editor.editing import ComponentController
from tyx.ui.components.equation import InlineEquation
from tyx.ui.components.arguments import ArgumentField


if TYPE_CHECKING:
	from tyx.ui.app import Application

BUNDLED_THEMES = {'TyX': 'tyx', 'BeOS': 'beos', 'Irixium': 'irixium', 'Plastik': 'plastik', 'QNX': 'qnx', 'KDE Plasma': 'kde'}

class AppearanceController:
	"""Apply preferences and document visual settings to the workspace."""

	def __init__(self, app: Application) -> None:
		"""Initialize the appearance controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.app = app
		self.timer: str | None = None
		self.wheel_remainder = 0.0

	def close(self) -> None:
		"""Close the appearance controller and release its resources."""
		if self.timer is not None: self.app.after_cancel(self.timer)
		self.timer = None

	def detect_themes(self) -> list[str]:
		"""Detect the themes.

		Returns
		-------
		list[str]
			Collected values in the order and structure defined by this
			operation.
		"""
		themes=set(self.app.style.theme_names()) | BUNDLED_THEMES.keys()
		for package in self.app.tk.call('package','names'):
			if str(package).startswith('ttk::theme::'):themes.add(str(package).removeprefix('ttk::theme::'))
		return sorted(themes)

	def prepare_theme(self, name: str) -> None:
		"""Prepare the theme.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		"""
		if name in self.app.style.theme_names():return
		previous=self.app.style.theme_use()
		try:
			if name in BUNDLED_THEMES:
				from importlib import import_module
				module=import_module('tyx.ui.themes.'+BUNDLED_THEMES[name])
				if name=='KDE Plasma':self.app.kde_theme=module.KDETheme(self.app.style)
				else:getattr(module,'register_'+BUNDLED_THEMES[name]+'_theme')(self.app.style)
			else:self.app.tk.call('package','require','ttk::theme::'+name)
			if name not in self.app.style.theme_names():raise ValueError('The selected theme did not register itself.')
		except tk.TclError as error:raise ValueError(f'Could not load theme {name}: {error}') from error
		finally:
			if self.app.style.theme_use()!=previous:self.app.style.theme_use(previous)

	def toggle_toolbar(self, persist: bool=True) -> None:
		"""Toggle the toolbar.

		Parameters
		----------
		persist : bool, optional
			Whether to save the changed values in user preferences.
		"""
		visible=self.app.toolbar_visible.get()
		self.app.toolbar_dock.set_visible('main',visible)
		if persist:
			try:self.app.preferences.update(appearance=replace(self.app.preferences.snapshot().appearance, toolbar_visible=visible))
			except OSError as error:self.app.status.set(f'Toolbar visibility changed for this session; could not save preferences: {error}')

	def configure_toolbar(self, persist: bool=True) -> None:
		"""Configure the toolbar.

		Parameters
		----------
		persist : bool, optional
			Whether to save the changed values in user preferences.
		"""
		mode = self.app.toolbar_display.get()
		self.app.style_toolbar_buttons(self.app.toolbar_buttons)
		for session in self.app.all_sessions():
			self.app.style_toolbar_buttons(getattr(session, "toolbar_buttons", {}))
		if persist:
			try:
				self.app.preferences.update(appearance=replace(self.app.preferences.snapshot().appearance, toolbar_display=mode, editor_background=self.app.editor_background), editing=replace(self.app.preferences.snapshot().editing, inline_commands=tuple(self.app.inline_commands)))
			except OSError as error:
				self.app.status.set(f"Toolbar appearance changed for this session; could not save preferences: {error}")

	def style_toolbar_buttons(self, buttons: dict[str, ttk.Button | ttk.Checkbutton]) -> None:
		"""Style the toolbar buttons.

		Parameters
		----------
		buttons : dict[str, ttk.Button | ttk.Checkbutton]
			Buttons used by this operation.
		"""
		mode = self.app.toolbar_display.get()
		for label, button in buttons.items():
			button.configure(text="" if mode == "icons" else label, image="" if mode == "text" else self.app.toolbar_icons[label], compound="left", width=0)

	def choose_editor_background(self) -> None:
		"""Choose the editor background."""
		_, color = colorchooser.askcolor(color=self.app.editor_background, title="Editor background", parent=self.app)
		if color:
			self.app.configure_editor_background(color)

	def configure_inline_commands(self) -> tyx.ui.dialogs.preferences.PreferencesDialog:
		"""Configure the inline commands.

		Returns
		-------
		tyx.ui.dialogs.preferences.PreferencesDialog
			Value produced by the requested operation.
		"""
		return self.app.show_preferences('Inline commands')

	def set_inline_commands(self, names: list[str]) -> None:
		"""Set the inline commands.

		Parameters
		----------
		names : list[str]
			Names used by this operation.
		"""
		from tyx.core.commands import normalize_commands
		commands = normalize_commands(names)
		if commands == self.app.inline_commands:
			return
		if any(view.draft is not None for tab in self.app.tabs for view in tab.views):
			raise ValueError("Apply or cancel component edits before changing the command list.")
		self.app.inline_commands = commands
		for tab in self.app.tabs: self.app.document_changed(tab,tab.editor.source_offset("insert"))
		try:
			self.app.preferences.update(appearance=replace(self.app.preferences.snapshot().appearance, toolbar_display=self.app.toolbar_display.get(), editor_background=self.app.editor_background), editing=replace(self.app.preferences.snapshot().editing, inline_commands=tuple(commands)))
		except OSError as error:
			self.app.status.set(f"Inline commands changed for this session; could not save preferences: {error}")

	def apply_editor_indentation(self) -> None:
		"""Refresh tab stops and wrapping without changing source or open drafts."""
		def visit(widget: tk.Canvas|tyx.ui.menus.Menu) -> None:
			"""Visit the apply editor indentation.

			Parameters
			----------
			widget : tk.Canvas | tyx.ui.menus.Menu
				Widget to configure, inspect or associate with the operation.
			"""
			if isinstance(widget,tk.Text):
				apply_tabs(widget)
				if isinstance(widget,WritingText): widget.decorate_lists()
			for child in widget.winfo_children(): visit(child)
		visit(self.app)
		for session in self.app.render_sessions():
			if hasattr(session,'adjust_height'): session.adjust_height()
			if hasattr(session,'schedule'): session.schedule()

	def apply_editor_fonts(self) -> None:
		"""Refresh named fonts in place, preserving document and draft buffers."""
		for tab in self.app.tabs: tab.refresh_fonts()
		for session in self.app.render_sessions(): self.app.refresh_session_fonts(session)

	def refresh_session_fonts(self,session: ComponentController) -> None:
		"""Share font, tab, gutter and geometry updates between zoom/preferences.

			Parameters
			----------
			session : ComponentController
				Root, editable fragment or preview controller to update.
			"""
		if isinstance(session.editor, WritingText):
			session.editor.decorate_lists()
			from tyx.ui.editor.emphasis import highlight_emphasis
			highlight_emphasis(session.editor)
			session.editor.spelling.schedule_paint()
		widgets = [session.editor]
		if isinstance(session.draft, InlineEquation): widgets.append(session.draft.code)
		if isinstance(session.draft, ArgumentField): widgets.append(session.draft.arguments_text)
		for widget in widgets:
			if hasattr(widget, 'command_font'):
				refresh_command_font(widget)
			apply_tabs(widget)
		session.refresh_gutter_font()
		session.invalidate_layout()
		if hasattr(session,'adjust_height'): session.adjust_height()
		if session.draft is not None: session.draft.schedule_layout()
		if hasattr(session,'schedule'): session.schedule()

	def apply_editor_colors(self, colors: dict[str, str]) -> None:
		"""Apply the editor colors.

		Parameters
		----------
		colors : dict[str, str]
			Editor palette mapping display roles to color values.
		"""
		from tyx.ui.editor.colors import validate_colors, recolor_widget, configure_editor_styles
		before = self.app.editor_colors
		self.app.editor_colors = validate_colors(colors)
		self.app.editor_background = self.app.editor_colors['background']
		configure_editor_styles(self.app)
		recolor_widget(self.app)
		if any(before[key] != self.app.editor_colors[key] for key in ('folded_background', 'folded_foreground')):
			self.app.refresh_figure_previews()
		if any(before[key] != self.app.editor_colors[key] for key in ('equation_background', 'display_equation_background', 'equation_foreground')):
			self.app.refresh_equation_previews()

	def configure_editor_background(self, color: str) -> None:
		"""Configure the editor background.

		Parameters
		----------
		color : str
			Color assigned to the requested display role.
		"""
		if not Preferences.valid_background(color):
			raise ValueError("Editor background must be a six-digit hexadecimal color.")
		self.app.apply_editor_colors({**self.app.editor_colors, 'background': color.lower()})
		try:
			self.app.preferences.update(appearance=replace(self.app.preferences.snapshot().appearance, toolbar_display=self.app.toolbar_display.get(), editor_background=self.app.editor_background), editing=replace(self.app.preferences.snapshot().editing, inline_commands=tuple(self.app.inline_commands)))
		except OSError as error:
			self.app.status.set(f"Editor background changed for this session; could not save preferences: {error}")

	def queue_zoom(self,value: float | str) -> None:
		"""Queue the zoom.

		Parameters
		----------
		value : float | str
			Value to validate, assign or convert.
		"""
		zoom = normalize_zoom(value)
		self.app.zoom_value.set(zoom)
		self.app.zoom_text.set(f'{zoom}%')
		if self.timer is not None: self.app.after_cancel(self.timer)
		self.timer = self.app.after(25,lambda: self.app.set_zoom(zoom))

	def set_zoom(self,value: int) -> None:
		"""Set the zoom.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		"""
		if self.timer is not None: self.app.after_cancel(self.timer); self.timer = None
		if self.app.active_view.set_view_zoom(value):return
		tab = self.app.active_tab
		zoom = normalize_zoom(value)
		self.app.zoom_value.set(zoom); self.app.zoom_text.set(f'{zoom}%')
		if tab.zoom==zoom: return
		anchor = tab.editor.source_offset('@0,0')
		tab.zoom = zoom; tab.refresh_fonts()
		for session in [session for view in tab.views for session in view.render_sessions()]:
			for view in getattr(session.editor,'_views',{}).values():
				if view.span.kind=='equation' and not view.draft:
					request = session.equation_request(view.span)
					view.widget.render_request = request
					view.widget.preview_binding.reset(request)
				elif view.span.kind in ('figure', 'custom_command') and not view.draft:view.widget.refresh_preview()
			session.requests = [view.widget.render_request for view in getattr(session.editor,'_views',{}).values() if view.span.kind=='equation' and not view.draft]
			if isinstance(session.draft,InlineEquation):
				draft = session.draft
				draft.result = None
				if draft.preview_request is not None:
					draft.preview_request = session.equation_request(draft.span,draft.value)
					draft.key = draft.preview_request.key
			self.app.refresh_session_fonts(session)
		tab.editor.yview(tab.editor.widget_index(anchor))
		self.app.poll_zoom_images(tab)

	def poll_zoom_images(self,tab: DocumentTab) -> None:
		# Every request includes the zoom factor; Typst renders at its target PPI.
		"""Poll the zoom images.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		self.app.queue_rendering()

	def adjust_zoom_from_wheel(self,event: types.SimpleNamespace,forced_units: int | None=None) -> str:
		"""Return the adjust zoom from wheel for the appearance controller.

		Parameters
		----------
		event : types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		forced_units : int | None, optional
			Forced units used by this operation.

		Returns
		-------
		str
			The adjust zoom from wheel for the appearance controller.
		"""
		if forced_units is not None: steps = -forced_units/3
		else:
			delta = float(getattr(event,'delta',0))
			steps = delta/(4 if self.app.tk.call('tk','windowingsystem')=='aqua' else 120)
		if self.wheel_remainder*steps<0: self.wheel_remainder = 0.0
		self.wheel_remainder += steps
		whole = int(self.wheel_remainder)
		self.wheel_remainder -= whole
		if whole: self.app.queue_zoom(self.app.zoom_value.get()+whole*ZOOM_STEP)
		return 'break'

	def toggle_spelling(self, from_toolbar: bool=False) -> None:
		"""Toggle the spelling.

		Parameters
		----------
		from_toolbar : bool, optional
			Whether to enable from toolbar for this operation.
		"""
		if not from_toolbar: self.app.spell_enabled.set(not self.app.spell_enabled.get())
		self.app.preferences.update(spelling=replace(self.app.preferences.snapshot().spelling, spell_enabled=self.app.spell_enabled.get()))
		self.app.refresh_spelling()

	def refresh_spelling(self) -> None:
		"""Refresh the spelling."""
		if self.app.spell_enabled.get() and self.app.spell_service is None:self.app.ensure_spelling()
		for session in self.app.render_sessions():
			if hasattr(session.editor, 'spelling'): session.editor.spelling.schedule(force=True)
