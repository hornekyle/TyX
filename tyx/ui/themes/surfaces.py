"""Follow ttk colors on explicitly registered classic Tk interface surfaces."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tkinter
	import tkinter as tk
	import tyx.ui.app
	import tyx.ui.dialogs.prompts
	import tyx.ui.dialogs.external
	import tyx.ui.dialogs.files
	import tyx.ui.dialogs.help
	import tyx.ui.dialogs.preferences


from tkinter import ttk
from weakref import WeakKeyDictionary


def surface_options(style: ttk.Style, role: str) -> dict[str, str]:
	"""Return the surface options for the surfaces.

	Parameters
	----------
	style : ttk.Style
		Style used by this operation.
	role : str
		Named editor color, font or formatting role.

	Returns
	-------
	dict[str, str]
		The surface options for the surfaces.
	"""
	if role=='panel':return {'background':style.lookup('TFrame','background') or '#d9d9d9'}
	if role!='field':raise ValueError('Unknown theme surface role.')
	foreground=style.lookup('TEntry','foreground') or '#000000'
	selection=style.lookup('TEntry','selectbackground') or style.lookup('Treeview','background',('selected',)) or '#336699'
	return dict(background=style.lookup('TEntry','fieldbackground') or '#ffffff',foreground=foreground,
		insertbackground=foreground,selectbackground=selection,
		selectforeground=style.lookup('TEntry','selectforeground') or '#ffffff',
		inactiveselectbackground=selection,highlightbackground=style.lookup('TFrame','background') or '#d9d9d9',
		highlightcolor=style.lookup('TEntry','bordercolor') or '#888888')


def register_surface(widget: tk.Widget, role: str='panel') -> None:
	"""Opt in without touching document colors or explicitly colored widgets.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	role : str, optional
		Registered theme surface role, such as ``panel`` or ``field``.
		Defaults to ``'panel'``.
	"""
	widget.theme_surface=role
	manager=getattr(widget._root(),'theme_surfaces',None)
	if manager is not None:manager.register(widget,role)
	else:widget.configure(**surface_options(ttk.Style(widget),role))


class ThemeSurfaces:
	"""Coalesce theme notifications and configure only options that changed.

	Parameters
	----------
	root : tkinter.Tk
		Application interpreter owning the affected widgets.
	style : tkinter.ttk.Style
		Style associated with the application's Tcl interpreter.
	"""
	def __init__(self,root: tk.Tk,style: ttk.Style) -> None:
		"""Initialize the theme surfaces.

		Parameters
		----------
		root : tk.Tk
			Root directory or owning application for this operation.
		style : ttk.Style
			Style used by this operation.
		"""
		self.root = root; self.style = style; self.widgets = WeakKeyDictionary(); self.timer = None; self.closed = False
		self.binding = root.bind('<<ThemeChanged>>',self.schedule,add=True)
		self.register(root,'panel')

	def register(self,widget: tkinter.Toplevel|tkinter.Widget|tyx.ui.app.Application,role: str) -> None:
		"""Register the theme surfaces.

		Parameters
		----------
		widget : tkinter.Toplevel | tkinter.Widget | tyx.ui.app.Application
			Widget to configure, inspect or associate with the operation.
		role : str
			Named editor color, font or formatting role.
		"""
		widget.theme_surface=role;self.widgets[widget]=role
		self.apply(widget,surface_options(self.style,role))

	def apply(self,widget: tkinter.Widget|tyx.ui.app.Application|tyx.ui.dialogs.prompts.ColorDialog|tyx.ui.dialogs.prompts.MessageDialog|tyx.ui.dialogs.prompts.StringDialog|tyx.ui.dialogs.external.ExternalReview|tyx.ui.dialogs.files.FileDialog|tyx.ui.dialogs.help.MarkdownWindow|tyx.ui.dialogs.preferences.PreferencesDialog,options: dict[str, str]) -> None:
		"""Apply the theme surfaces.

		Parameters
		----------
		widget : tkinter.Widget | tyx.ui.app.Application | tyx.ui.dialogs.prompts.ColorDialog | tyx.ui.dialogs.prompts.MessageDialog | tyx.ui.dialogs.prompts.StringDialog | tyx.ui.dialogs.external.ExternalReview | tyx.ui.dialogs.files.FileDialog | tyx.ui.dialogs.help.MarkdownWindow | tyx.ui.dialogs.preferences.PreferencesDialog
			Widget to configure, inspect or associate with the operation.
		options : dict[str, str]
			Additional configuration options for the underlying API.
		"""
		background=getattr(widget,'theme_surface_background',None)
		if background is not None:options={**options,'background':background}
		changes={key:value for key,value in options.items() if str(widget.cget(key))!=str(value)}
		if changes:widget.configure(**changes)

	def schedule(self,event: tkinter.Event | None=None) -> None:
		"""Schedule deferred theme surfaces work without duplicating its timer.

		Parameters
		----------
		event : tkinter.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if event is not None and event.widget is not self.root:return
		if not self.closed and self.timer is None:self.timer=self.root.after_idle(self.refresh)

	def refresh(self) -> None:
		"""Refresh the theme surfaces from its current state."""
		if self.closed:return
		if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
		options={role:surface_options(self.style,role) for role in set(self.widgets.values())}
		for widget,role in list(self.widgets.items()):
			if widget.winfo_exists():self.apply(widget,options[role])
			else:self.widgets.pop(widget,None)

	def close(self) -> None:
		"""Close the theme surfaces and release its resources."""
		self.closed=True
		if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
		self.root.unbind('<<ThemeChanged>>',self.binding);self.widgets.clear()
