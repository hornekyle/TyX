"""Persistent editor palette, shared by editable and folded document surfaces."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.menus


from tyx.settings.colors import COLOR_ROLES, DEFAULT_COLORS, TAG_COLORS, valid_color, validate_colors
import tkinter as tk
from tkinter import ttk
from tyx.ui.editor.tabulation import apply_tabs
from tyx.settings.color_sequence import TAB10, tint

# key: (user-visible name, default RGB)


def palette(widget: tk.Widget) -> dict[str, str]:
	"""Return the palette for the colors.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.

	Returns
	-------
	dict[str, str]
		The palette for the colors.
	"""
	return getattr(widget._root(), 'editor_colors', DEFAULT_COLORS)


def text_options(widget: tk.Widget, folded: bool=False) -> dict[str, str]:
	"""Return the text options for the colors.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.
	folded : bool, optional
		Whether to enable folded for this operation.

	Returns
	-------
	dict[str, str]
		The text options for the colors.
	"""
	colors = palette(widget)
	return dict(background=colors['folded_background' if folded else 'background'],
		foreground=colors['folded_foreground' if folded else 'foreground'],
		insertbackground=colors['cursor'], selectbackground=colors['selection_background'],
		selectforeground=colors['selection_foreground'], inactiveselectbackground=colors['inactive_selection_background'],
		highlightbackground=colors['border'], highlightcolor=colors['focus_border'])


def color_widget(widget: tk.Widget, **roles: str) -> None:
	"""Register colored options for updates without rebuilding widgets.

	Register colored options so existing widgets can be updated without
	rebuilding.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	**roles : dict, optional
		Widget configuration options mapped to named editor-palette roles.
	"""
	widget.editor_color_roles = roles
	widget.configure(**{option: palette(widget)[key] for option, key in roles.items()})


def color_equation_box(frame: tk.Frame | ttk.Frame, label: tk.Label | ttk.Label, display: bool) -> None:
	"""Apply separate inline/display palette roles to an equation image box.

	Parameters
	----------
	frame : tkinter.Frame or tkinter.ttk.Frame
		Outer preview container holding the one-pixel border.
	label : tkinter.Label or tkinter.ttk.Label
		Image/loading/error surface inside the border.
	display : bool
		Use the distinct display-equation background and border roles.
	"""
	background='display_equation_background' if display else 'equation_background'
	border='display_equation_border' if display else 'inline_equation_border'
	if isinstance(frame,ttk.Frame):
		style='DisplayEquationPreview.TFrame' if display else 'InlineEquationPreview.TFrame'
		manager=ttk.Style(frame)
		if manager.lookup(style,'background')!=palette(frame)[border]:manager.configure(style,background=palette(frame)[border])
		frame.configure(style=style,padding=1,borderwidth=0,relief='flat')
		frame.equation_border_role=border
	else:
		frame.configure(padx=1,pady=1,borderwidth=0)
		color_widget(frame,background=border)
	color_widget(label,background=background,foreground='equation_foreground')
	label.configure(anchor='w');label.pack_configure(anchor='w',fill='both',expand=True)



def configure_label_style(widget: tk.Widget) -> None:
	"""Initialize label-entry colors only when the shared style differs.

	Parameters
	----------
	widget : tkinter.Widget
		Widget providing the active interpreter and editor palette.
	"""
	colors=palette(widget);style=ttk.Style(widget);name='EditorLabel.TEntry'
	options=dict(fieldbackground=colors['background'],foreground=colors['labels'],insertcolor=colors['cursor'])
	changes={key:value for key,value in options.items() if style.lookup(name,key)!=value}
	if changes:style.configure(name,**changes)
	for option,color in (('selectbackground',colors['selection_background']),('selectforeground',colors['selection_foreground'])):
		values=[('!disabled',color)]
		if style.map(name,option)!=values:style.map(name,**{option:values})


def configure_editor_styles(widget: tk.Widget) -> None:
	"""Prepare shared palette styles on startup, theme or palette changes.

	Parameters
	----------
	widget : tkinter.Widget
		Widget providing the interpreter and editor palette.
	"""
	configure_label_style(widget)
	style=ttk.Style(widget);colors=palette(widget)
	for name,role in (('InlineEquationPreview.TFrame','inline_equation_border'),('DisplayEquationPreview.TFrame','display_equation_border')):
		if style.lookup(name,'background')!=colors[role]:style.configure(name,background=colors[role])

def recolor_widget(widget: tk.Canvas|tyx.ui.menus.Menu) -> None:
	"""Apply registered palette roles to a widget and its relevant children.

	Parameters
	----------
	widget : tk.Canvas | tyx.ui.menus.Menu
		Widget to configure, inspect or associate with the operation.
	"""
	colors = palette(widget)
	if isinstance(widget, tk.Text):
		if getattr(widget,'theme_surface',None)!='field':widget.configure(**text_options(widget, getattr(widget, 'folded_colors', False)))
		apply_tabs(widget)
		if hasattr(widget,'style_source'):widget.style_source()
		for tag, key in TAG_COLORS.items():
			if tag in widget.tag_names(): widget.tag_configure(tag, foreground=colors[key])
		if 'code' in widget.tag_names(): widget.tag_configure('code', background=colors['help_code_background'])
		if hasattr(widget, 'comparison_color_role'):
			widget.tag_configure('difference', background=colors[widget.comparison_color_role])
		for tag in widget.tag_names():
			if str(tag).startswith('link_'): widget.tag_configure(tag, foreground=colors['help_link'])
	if hasattr(widget,'equation_border_role') and isinstance(widget,ttk.Frame):
		manager=ttk.Style(widget);style=widget.cget('style');background=colors[widget.equation_border_role]
		if manager.lookup(style,'background')!=background:manager.configure(style,background=background)
	if hasattr(widget, 'editor_color_roles'):
		widget.configure(**{option: colors[key] for option, key in widget.editor_color_roles.items()})
	if isinstance(widget, tk.Canvas):
		if 'line_number' in widget.gettags('all'): widget.itemconfigure('line_number', fill=colors['gutter_foreground'])
		if 'divider' in widget.gettags('all'): widget.itemconfigure('divider', fill=colors['folded_border'])
	if getattr(widget, 'editor_label_field', False):
		widget.configure(foreground=colors['labels'])
	if hasattr(widget, 'spelling'):
		for canvas in widget.spelling.canvases: canvas.itemconfigure(canvas.line, fill=colors['spelling'])
		widget.spelling.schedule_paint()
	for child in widget.winfo_children(): recolor_widget(child)


__all__ = ['COLOR_ROLES', 'DEFAULT_COLORS', 'TAB10', 'TAG_COLORS', 'apply_tabs', 'color_widget', 'palette', 'recolor_widget', 'text_options', 'tint', 'valid_color', 'validate_colors']
