"""Live, Qt-free Plasma colors and font-aware ttk sizing."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import pathlib
	import types


from tyx.settings.theme_types import PaletteSnapshot, ThemeSettings
from tyx.platform.desktop_settings import DEFAULTS, COLOR_KEYS, locations, parser, color, palette_snapshot
import configparser
from concurrent.futures import ThreadPoolExecutor
from tyx.services.file_events import FileEvents
from tyx.ui.completion_dispatch import CompletionDispatcher
import os
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont, ttk
from weakref import WeakSet

PLASMA='KDE Plasma'


def theme_settings(c: dict[str, str],font: tkfont.Font | None=None,linespace: int=16) -> ThemeSettings:
	"""Return the theme settings for the kde.

	Parameters
	----------
	c : dict[str, str]
		Third operand or boundary of the operation.
	font : tkfont.Font | None, optional
		Font used to measure or display the text.
	linespace : int, optional
		Linespace used by this operation.

	Returns
	-------
	ThemeSettings
		The theme settings for the kde.
	"""
	settings: ThemeSettings = {'.':{'configure':dict(background=c['window'],foreground=c['text'],fieldbackground=c['view'],selectbackground=c['highlight'],selectforeground=c['highlight_text'],bordercolor=c['border'],lightcolor=c['button'],darkcolor=c['border'],troughcolor=c['alternate'],focuscolor=c['highlight'],arrowcolor=c['button_text'],indicatorforeground=c['text'],indicatorbackground=c['view']), 'map':{'foreground':[('disabled',c['disabled'])],'arrowcolor':[('disabled',c['disabled'])]}}}
	if font:settings['.']['configure']['font']=font
	for kind in ('TFrame','TLabel','TLabelframe','TLabelframe.Label','TCheckbutton','TRadiobutton','TNotebook','TScale','TSizegrip'):
		settings[kind]={'configure':dict(background=c['window'],foreground=c['text']),'map':{'background':[('disabled',c['window']),('active',c['window']),('selected',c['window'])]}}
	for kind in ('TButton','TMenubutton','Treeview.Heading'):
		settings[kind]={'configure':dict(background=c['button'],foreground=c['button_text'],padding=(6,3),width=0),'map':{'background':[('disabled',c['button']),('pressed',c['highlight']),('active',c['button'])],'foreground':[('disabled',c['disabled'])]}}
	for kind in ('TEntry','TCombobox','TSpinbox'):
		settings[kind]={'configure':dict(fieldbackground=c['view'],foreground=c['view_text'],selectbackground=c['highlight'],selectforeground=c['highlight_text'],insertcolor=c['view_text'],padding=3),'map':{'fieldbackground':[('disabled',c['window']),('readonly',c['button'])],'foreground':[('disabled',c['disabled']),('readonly',c['button_text'])],'selectbackground':[('readonly','!focus',c['button']),('focus',c['highlight'])],'selectforeground':[('readonly','!focus',c['button_text']),('focus',c['highlight_text'])]}}
	settings['Treeview']={'configure':dict(background=c['view'],fieldbackground=c['view'],foreground=c['view_text'],rowheight=linespace+6),'map':{'background':[('selected',c['highlight'])],'foreground':[('selected',c['highlight_text']),('disabled',c['disabled'])]}}
	settings['TNotebook.Tab']={'configure':dict(background=c['button'],foreground=c['button_text'],padding=(7,3)),'map':{'background':[('selected',c['view']),('active',c['alternate'])],'foreground':[('disabled',c['disabled'])]}}
	for orient in ('Horizontal','Vertical'):
		settings[orient+'.TProgressbar']={'configure':dict(background=c['highlight'],troughcolor=c['alternate'])}
		settings[orient+'.TScrollbar']={'configure':dict(background=c['button'],troughcolor=c['alternate'],arrowsize=max(14,round(linespace*.85))),'map':{'background':[('active',c['highlight']),('pressed',c['highlight'])]}}
	if font:
		for kind in ('TNotebook.Tab','Treeview','Treeview.Heading','TLabel','TButton','TEntry','TCombobox','TSpinbox','TCheckbutton','TRadiobutton','TLabelframe.Label'):
			settings.setdefault(kind,{}).setdefault('configure',{})['font']=font
	return settings


class KDETheme:
	"""Read Plasma settings without Qt and update chrome without touching editors.

	Parameters
	----------
	style : tkinter.ttk.Style
		Style associated with the application's Tcl interpreter.
	snapshot : dict, optional
		Previously discovered Plasma theme settings or menu snapshot.
	"""

	def __init__(self,style: ttk.Style,*,snapshot: dict[str, bool | dict[str, str] | str | tuple[tuple[tuple[str, int, int], ...], tuple[tuple[str, str], ...], None, str] | None]=None) -> None:
		"""Initialize the kdetheme.

		Parameters
		----------
		style : ttk.Style
			Style used by this operation.
		snapshot : dict[str, bool | dict[str, str] | str | tuple[tuple[tuple[str, int, int], ...], tuple[tuple[str, str], ...], None, str] | None], optional
			Captured immutable state to read, compare or restore.
		"""
		self.style = style; self.root = style.master
		self.status = tk.StringVar(self.root,value='KDE Plasma follows desktop colors and the interface font.')
		self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix='plasma-colors')
		self.timer=self.future=self.layout_timer=None;self.closed = False
		self.selected = False; self.managed = WeakSet()
		self.geometry_theme=style.theme_use()
		self.ui_font = tkfont.Font(root=self.root,**tkfont.nametofont('TkDefaultFont',root=self.root).actual())
		# The small palette files are read before widgets are created, avoiding
		# a default-colored startup followed by a delayed palette/font switch.
		if snapshot is None:snapshot=palette_snapshot()
		self.colors = snapshot['colors']; self.fingerprint = snapshot['fingerprint']
		self.configure_font(snapshot['font'])
		style.theme_create(PLASMA,parent='clam',settings=theme_settings(self.colors,self.ui_font,self.ui_font.metrics('linespace')))
		self.set_status(snapshot)
		self.root.bind_all('<Map>',self.mapped,add=True)
		self.root.bind_all('<<ThemeChanged>>',self.theme_changed,add=True)
		self.dispatcher=CompletionDispatcher(self.root)
		self.events=FileEvents(self.root,self.files_changed)
		self.focus_binding=self.root.bind("<FocusIn>",self.focus_changed,add=True)
		self.dirty=False
		self.refresh()

	def configure_font(self,value: tuple[str, int] | None) -> None:
		"""Configure the font.

		Parameters
		----------
		value : tuple[str, int] | None
			Value to validate, assign or convert.
		"""
		if value:self.ui_font.configure(family=value[0],size=value[1])
		else:self.ui_font.configure(**tkfont.nametofont('TkDefaultFont',root=self.root).actual())

	def set_status(self,snapshot: PaletteSnapshot) -> None:
		"""Set the status.

		Parameters
		----------
		snapshot : PaletteSnapshot
			Captured immutable state to read, compare or restore.
		"""
		self.status.set('Following '+snapshot['scheme']+'.' if snapshot['found'] else 'No KDE configuration found; using the default Plasma palette.')

	def watch_paths(self, scheme: str) -> None:
		"""Subscribe to KDE configuration and the selected color scheme."""
		configs,data=locations()
		paths={p/'kdeglobals' for p in configs}
		if scheme and Path(scheme).name==scheme:
			paths.update(p/'color-schemes'/f'{scheme}.colors' for p in data)
		self.events.update(paths if self.style.theme_use()==PLASMA else set())

	def files_changed(self, paths) -> None:
		if self.style.theme_use()==PLASMA:self.refresh()

	def focus_changed(self,event) -> None:
		if event.widget is self.root and self.events.observer is None and self.style.theme_use()==PLASMA:self.refresh()

	def refresh(self) -> None:
		"""Request a palette update in response to a change."""
		if self.closed:return
		self.schedule_layout()
		if self.style.theme_use()!=PLASMA:
			self.events.update(set());return
		if self.future is not None:self.dirty=True;return
		self.watch_paths(getattr(self,'scheme',''))
		self.future=self.pool.submit(palette_snapshot)
		self.dispatcher.watch(self.future,self.completed)

	def theme_changed(self,event: tk.Event | None=None) -> None:
		"""Handle changes to the theme.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closed or event is not None and event.widget is not self.root:return
		theme=self.style.theme_use()
		if event is None or theme!=self.geometry_theme:
			self.geometry_theme=theme;self.refresh()

	def schedule_layout(self) -> None:
		"""Schedule the layout."""
		if self.layout_timer is None:self.layout_timer=self.root.after_idle(self.refresh_geometry)

	def mapped(self,event: tk.Event|types.SimpleNamespace) -> None:
		"""Refresh native integration when the window becomes visible.

		Parameters
		----------
		event : tk.Event | types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closed:return
		widget=event.widget
		if isinstance(widget,tk.Widget) and not isinstance(widget,(tk.Listbox,tk.Toplevel,tk.Menu)):return
		active=self.style.theme_use()==PLASMA
		try:kind=self.root.tk.call('winfo','class',str(widget))
		except tk.TclError:return
		if kind=='Listbox':
			c=self.colors
			options=dict(background=c['view'],foreground=c['view_text'],selectbackground=c['highlight'],selectforeground=c['highlight_text']) if active else dict(background=self.style.lookup('TEntry','fieldbackground') or '#ffffff',foreground=self.style.lookup('TEntry','foreground') or '#000000',selectbackground=self.style.lookup('Treeview','background',('selected',)) or '#336699',selectforeground=self.style.lookup('Treeview','foreground',('selected',)) or '#ffffff')
			self.root.tk.call(str(widget),'configure',*[value for pair in options.items() for value in ('-'+pair[0],pair[1])])
		if isinstance(widget,(tk.Toplevel,tk.Tk)) and (active or widget in self.managed):
			widget.configure(background=self.colors['window'] if active else self.style.lookup('TFrame','background') or '#d9d9d9')
			if active:self.managed.add(widget)
		if isinstance(widget,tk.Menu):
			if active:
				if not hasattr(widget,'_plasma_defaults'):
					widget._plasma_defaults={key:widget.cget(key) for key in ('background','foreground','activebackground','activeforeground','disabledforeground','font')}
				c=self.colors
				widget.configure(background=c['window'],foreground=c['text'],activebackground=c['highlight'],activeforeground=c['highlight_text'],disabledforeground=c['disabled'],font=self.ui_font)
				self.managed.add(widget)
			elif widget in self.managed:widget.configure(**widget._plasma_defaults)

	def refresh_geometry(self) -> None:
		"""Refresh the geometry."""
		self.layout_timer=None
		if self.closed:return
		from types import SimpleNamespace
		pending=[self.root]
		while pending:
			widget=pending.pop();pending.extend(widget.winfo_children())
			if isinstance(widget,(tk.Tk,tk.Toplevel,tk.Menu)):self.mapped(SimpleNamespace(widget=widget))
			# Notebook caches per-tab geometry; reconfigure the same text after
			# a style/font change so its measured width and height are rebuilt.
			if isinstance(widget,(ttk.Button,ttk.Checkbutton,ttk.Radiobutton,ttk.Menubutton)):
				widget.configure(text=widget.cget('text'))
			if widget.winfo_class()=='TNotebook':
				for tab in widget.tabs():widget.tab(tab,text=widget.tab(tab,'text'))
			fit=getattr(widget,'fit_interface',None)
			if fit is not None:fit()
		if self.style.theme_use()!=PLASMA:self.managed.clear()
		if hasattr(self.root,'theme_surfaces'):self.root.theme_surfaces.refresh()

	def completed(self,future) -> None:
		"""Apply a completed palette snapshot on the Tk thread."""
		if self.closed or future is not self.future:return
		self.future=None
		active=self.style.theme_use()==PLASMA
		try:
			snapshot=future.result()
			if active:
				self.scheme=snapshot['scheme'];self.watch_paths(self.scheme)
				if self.fingerprint!=snapshot['fingerprint']:
					self.fingerprint=snapshot['fingerprint'];self.colors=snapshot['colors']
					self.configure_font(snapshot['font'])
					self.style.theme_settings(PLASMA,theme_settings(self.colors,self.ui_font,self.ui_font.metrics('linespace')))
					self.schedule_layout()
				self.set_status(snapshot)
		except Exception as error:self.status.set('Plasma color update failed: '+str(error))
		if self.dirty:
			self.dirty=False
			if active:self.refresh()

	def close(self) -> None:
		"""Close the kdetheme and release its resources."""
		if self.closed:return
		self.closed=True
		self.events.close();self.dispatcher.close()
		self.root.unbind("<FocusIn>",self.focus_binding)
		for name in ('timer','layout_timer'):
			if getattr(self,name) is not None:self.root.after_cancel(getattr(self,name));setattr(self,name,None)
		if self.future is not None:self.future.cancel();self.future=None
		self.pool.shutdown(wait=False,cancel_futures=True)
		self.managed.clear();self.root=self.style=None


__all__ = ['COLOR_KEYS', 'DEFAULTS', 'KDETheme', 'PLASMA', 'PaletteSnapshot', 'ThemeSettings', 'color', 'locations', 'palette_snapshot', 'parser', 'theme_settings']
