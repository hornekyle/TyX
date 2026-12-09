"""Font-size based tab stops shared by indentation, wrapping and text fields."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tkinter import font as tkfont
	import tkinter
	import tkinter as tk


from tyx.settings.tabs import DEFAULT_TAB_WIDTH, MIN_TAB_WIDTH, MAX_TAB_WIDTH, validate_tab_width, indent_columns
from tkinter import font


def tab_width(widget: tkinter.Text) -> float:
	"""Return the tab width for the tabulation.

	Parameters
	----------
	widget : tkinter.Text
		Widget to configure, inspect or associate with the operation.

	Returns
	-------
	float
		The tab width for the tabulation.
	"""
	return getattr(getattr(widget._root(),'preferences',None),'tab_width',DEFAULT_TAB_WIDTH)


def tab_metrics(widget: tk.Widget, display_font: tkfont.Font | str | None=None) -> tuple[int, int]:
	"""Return the tab interval and space advance in Tk pixels.

	An em is the displayed font size, not the width of an M or a space.
	Negative Tk font sizes already specify pixels; positive sizes are points.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	display_font : tkinter.font.Font or str, optional
		Font object or font name whose em and space metrics determine tab
		stops.

	Returns
	-------
	tuple of int
		Tab interval and one-space advance, in Tk pixels.
	"""
	measure = font.Font(root=widget,font=display_font or widget.cget('font'))
	size = measure.actual('size')
	em = -size if size < 0 else widget.winfo_fpixels(f'{size}p')
	return max(1,round(em * tab_width(widget))), max(1,measure.measure(' '))


def tab_options(widget: tkinter.Text, display_font: str | font.Font | None=None) -> dict[str, str | tuple[int, str]]:
	"""Return the tab options for the tabulation.

	Parameters
	----------
	widget : tkinter.Text
		Widget to configure, inspect or associate with the operation.
	display_font : str | font.Font | None, optional
		Display font used by this operation.

	Returns
	-------
	dict[str, str | tuple[int, str]]
		The tab options for the tabulation.
	"""
	pixels, _ = tab_metrics(widget,display_font)
	return dict(tabs=(pixels,'left'),tabstyle='wordprocessor')


def apply_tabs(widget: tkinter.Text) -> None:
	"""Apply the tabs.

	Parameters
	----------
	widget : tkinter.Text
		Widget to configure, inspect or associate with the operation.
	"""
	widget.configure(**tab_options(widget))
	for tag in widget.tag_names():
		value=widget.tag_cget(tag,'font')
		if value:widget.tag_configure(tag,**tab_options(widget,value))


__all__ = ['DEFAULT_TAB_WIDTH', 'MAX_TAB_WIDTH', 'MIN_TAB_WIDTH', 'apply_tabs', 'indent_columns', 'tab_metrics', 'tab_options', 'tab_width', 'validate_tab_width']
