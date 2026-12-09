"""Wheel routing through embedded Tk widgets and nested document editors."""
from __future__ import annotations
from typing import Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText
	import tyx.ui.app
	import tyx.ui.editor.text


import tkinter as tk


def install_wheel_routing(widget: tk.Widget) -> None:
	"""Add one early bindtag to a widget subtree, leaving other handlers intact.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	"""
	root = widget._root()
	if not hasattr(root, "document_wheel_tag"):
		root.document_wheel_tag = "TyXDocumentWheel"
		root.document_wheel_remainder = 0.0
		root.bind_class(root.document_wheel_tag, "<MouseWheel>", lambda event: route_wheel(event, root))
		# Tk versions differ in the reported button number. Bind the direction
		# from the event sequence instead of inferring it from event.num.
		root.bind_class(root.document_wheel_tag, "<Button-4>", lambda event: route_wheel(event, root, -3))
		root.bind_class(root.document_wheel_tag, "<Button-5>", lambda event: route_wheel(event, root, 3))
	tag = root.document_wheel_tag
	if tag not in widget.bindtags():
		widget.bindtags((tag, *widget.bindtags()))
	if hasattr(root,"shortcuts"): root.shortcuts.install(widget)
	for child in widget.winfo_children():
		install_wheel_routing(child)


def scroll_targets(widget: tk.Widget) -> Iterator[tyx.ui.editor.text.WritingText]:
	"""Scroll the targets.

	Parameters
	----------
	widget : tk.Widget
		Widget to configure, inspect or associate with the operation.

	Yields
	------
	tyx.ui.editor.text.WritingText
		Successive values produced by this traversal or managed operation.
	"""
	seen = set()
	while widget is not None:
		target = widget if isinstance(widget, tk.Text) else getattr(widget, "wheel_editor", None)
		if target is not None and target not in seen:
			seen.add(target)
			yield target
		widget = getattr(widget, "master", None)


# Fixed screen-pixel distances approximate the former default wheel speed without
# treating a tall embedded editor as one oversized display line.
WHEEL_STEP = 48
ARROW_STEP = 16


def scroll_pixels(editor: WritingText, pixels: float) -> float:
	"""Move a Text viewport by pixels; return any unconsumed distance.

	Tk Text units are display lines, whose height can be that of a whole inline
	editor. Fractional views permit pixel positions inside those lines. Refresh
	the exact pixel extent before converting to a view fraction.

	Parameters
	----------
	editor : WritingText
		Document editor providing source-to-widget position mapping.
	pixels : float
		Signed vertical distance to scroll, in screen pixels.

	Returns
	-------
	float
		Signed distance not consumed by this text viewport.
	"""
	if not pixels or not editor.winfo_exists(): return float(pixels)
	count = editor.count('1.0','end','update','ypixels')
	total = (count[0] if isinstance(count,(tuple,list)) else count) or 0
	if total<=0: return float(pixels)
	before = editor.yview()
	if (pixels<0 and before[0]<=0) or (pixels>0 and before[1]>=1): return float(pixels)
	editor.yview_moveto(before[0]+pixels/total)
	moved = (editor.yview()[0]-before[0])*total
	remaining = pixels-moved
	return 0.0 if abs(remaining)<.5 else float(remaining)


def scroll_view(editor: WritingText, *args: str) -> None:
	"""Keep scrollbar dragging native; give arrows/pages pixel-sized movement.

	Parameters
	----------
	editor : WritingText
		Document editor providing source-to-widget position mapping.
	*args : tuple, optional
		Native yview operation arguments, such as ``("moveto", fraction)``
		or ``("scroll", count, unit)``.

	Returns
	-------
	None
		Scrollbar commands mutate the viewport; query it with ``editor.yview()``.
	"""
	if args and args[0]=='scroll':
		amount = int(args[1])
		step = ARROW_STEP if args[2]=='units' else max(1,round(editor.winfo_height()*.9))
		scroll_pixels(editor,amount*step)
		return
	editor.yview(*args)


def route_wheel(event: tk.Event, root: tk.Tk, forced_units: int | None=None) -> str | None:
	"""Use fixed pixel steps and bubble leftover motion through nested editors.

	Parameters
	----------
	event : tkinter.Event
		Tk event that triggered this callback.
	root : tkinter.Tk
		Application interpreter owning the affected widgets.
	forced_units : int, optional
		Wheel units supplied explicitly for X11 button events.

	Returns
	-------
	str or None
		``"break"`` after routing ordinary wheel motion, or the zoom
		handler's result.
	"""
	if getattr(event,'state',0) & 0x4 and hasattr(root,'adjust_zoom_from_wheel'):
		if hasattr(root,'workspace'):
			previous=root.active_view;root.workspace.focus_event(event)
			if previous is not root.active_view:
				(event.widget if isinstance(event.widget,tk.Text) else root.active_view.editor).focus_set()
		return root.adjust_zoom_from_wheel(event,forced_units)
	number = getattr(event,'num',None)
	if forced_units is not None:
		pixels = forced_units*WHEEL_STEP/3
	elif number in (4,5):
		pixels = -WHEEL_STEP if number==4 else WHEEL_STEP
	else:
		delta = float(getattr(event,'delta',0))
		pixels = -delta*ARROW_STEP if root.tk.call('tk','windowingsystem')=='aqua' else -delta/120*WHEEL_STEP
	if root.document_wheel_remainder*pixels<0: root.document_wheel_remainder=0.0
	root.document_wheel_remainder+=pixels
	distance=int(root.document_wheel_remainder)
	root.document_wheel_remainder-=distance
	if distance:
		for editor in scroll_targets(event.widget):
			distance=scroll_pixels(editor,distance)
			if not distance: break
	return 'break'
