"""Geometry helpers shared by editable and folded component surfaces."""
from __future__ import annotations
from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from tyx.ui.editor.text import WritingText
from tyx.ui.editor.colors import color_equation_box

def editor_content_width(editor: WritingText) -> int:
	"""Return the editor content width for the layout.

	Parameters
	----------
	editor : WritingText
		Text editor that owns the source-to-display projection.

	Returns
	-------
	int
		The editor content width for the layout.
	"""
	width = editor.winfo_width()
	if width <= 1:
		width = editor.winfo_reqwidth()
	inset = sum(editor.winfo_pixels(editor.cget(option)) for option in ("padx", "borderwidth", "highlightthickness"))
	return max(60, width - 2 * inset)

def stacked_requested_height(container: tk.Widget) -> int:
	"""Measure a packed vertical stack before geometry propagation.

	Measure a vertical pack stack without waiting for parent geometry
	propagation.

	Parameters
	----------
	container : tkinter.Widget
		Container whose vertically packed children are measured.

	Returns
	-------
	int
		Requested vertical stack height, including packing padding, in
		pixels.
	"""
	height = 0
	for child in container.pack_slaves():
		options = child.pack_info()
		value = options.get('pady', 0)
		padding = value if isinstance(value, (tuple, list)) else container.tk.splitlist(str(value))
		outside = sum(container.winfo_pixels(item) for item in padding) * (2 if len(padding) == 1 else 1)
		height += child.winfo_reqheight() + outside + 2 * container.winfo_pixels(options.get('ipady', 0))
	return max(1, height)

def component_content_width(editor: WritingText, widget: tk.Widget) -> int:
	"""Return the space between this embedded widget and the text's right edge.

	Mapped widgets supply their actual horizontal position. Off-screen widgets
	use the current text margins until Tk positions them, avoiding dependence
	on a stale bounding box or the height of an embedded display line.

	Parameters
	----------
	editor : WritingText
		Document editor providing source-to-widget position mapping.
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.

	Returns
	-------
	int
		Available width from the component's left edge to the containing
		text's right edge.
	"""
	width=editor.winfo_width()
	if width<=1: width=editor.winfo_reqwidth()
	inset=sum(editor.winfo_pixels(editor.cget(option)) for option in ('padx','borderwidth','highlightthickness'))
	left=inset+2
	if widget.winfo_ismapped():
		left=max(left,widget.winfo_x())
	else:
		span=getattr(widget,'source_span',None) or getattr(widget,'span',None)
		if span is not None and hasattr(editor,'widget_index'):
			index=editor.widget_index(span.start)
			margins={}
			for tag in editor.tag_names(index):
				for option in ('lmargin1','lmargin2'):
					value=editor.tag_cget(tag,option)
					if value!='': margins[option]=editor.winfo_pixels(value)
			left+=max([0,*margins.values()])
	return max(1,width-inset-2-left)

def track_component_position(widget: tk.Widget, callback: Callable[..., None]) -> None:
	"""Resize on horizontal repositioning, while ignoring vertical scrolls.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	callback : callable
		Zero-argument callback invoked when horizontal placement changes.
	"""
	last_x=None
	def configured(event: tk.Event) -> None:
		"""Update the track component position after its widget geometry changes.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		nonlocal last_x
		if event.x!=last_x:
			last_x=event.x
			callback()
	widget.bind('<Configure>',configured,add=True)



def component_line_width(editor: WritingText, widget: tk.Widget) -> int:
	"""Measure a whole display line rather than the space after preceding text.

	Parameters
	----------
	editor : WritingText
		Containing editor.
	widget : tkinter.Widget
		Component providing its source span for indentation lookup.

	Returns
	-------
	int
		Full line width after editor insets, embedded-window padding and margins.
	"""
	margins: dict[str,int]={}
	span=getattr(widget,'source_span',None) or getattr(widget,'span',None)
	if span is not None:
		for tag in editor.tag_names(editor.widget_index(span.start)):
			for option in ('lmargin1','lmargin2','rmargin'):
				value=editor.tag_cget(tag,option)
				if value!='':margins[option]=editor.winfo_pixels(value)
	return max(1,editor_content_width(editor)-4-max(0,margins.get('lmargin1',0),margins.get('lmargin2',0))-max(0,margins.get('rmargin',0)))


def fit_display_equation(editor: WritingText, frame: tk.Frame | ttk.Frame, label: tk.Label | ttk.Label) -> None:
	"""Keep a folded display equation as wide as its editor's display line.

	Parameters
	----------
	editor : WritingText
		Containing text editor, including nested fragment editors.
	frame : tkinter.Frame or tkinter.ttk.Frame
		Embedded equation container.
	label : tkinter.Label or tkinter.ttk.Label
		Rendered equation image or loading/error message.
	"""
	color_equation_box(frame,label,True)
	frame.layout_timer=None
	frame.pack_propagate(False)
	def fit() -> None:
		"""Fit the fit display equation."""
		frame.layout_timer=None
		if not frame.winfo_exists():return
		editor.app.root_application.references.layout_changed()
		width=component_line_width(editor,frame);height=max(1,label.winfo_reqheight())+2
		if frame.winfo_width()!=width or frame.winfo_height()!=height:frame.configure(width=width,height=height)
	def schedule(event: tk.Event | None=None) -> None:
		"""Schedule deferred fit display equation work without duplicating its timer.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if frame.layout_timer is None:frame.layout_timer=frame.after_idle(fit)
	binding=editor.bind('<Configure>',schedule,add=True)
	label.bind('<<EquationPreviewChanged>>',schedule,add=True)
	track_component_position(frame,schedule)
	def destroy(event: tk.Event) -> None:
		"""Destroy the fit display equation and release its resources.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget is not frame:return
		if frame.layout_timer is not None:frame.after_cancel(frame.layout_timer);frame.layout_timer=None
		if editor.winfo_exists():editor.unbind('<Configure>',binding)
	frame.bind('<Destroy>',destroy,add=True)
	schedule()
