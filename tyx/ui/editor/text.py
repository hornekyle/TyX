"""A shared Tk Text projection with atomic components and source-based edits."""
from __future__ import annotations
from collections.abc import Hashable, Sequence
from typing import Any, Iterator, TYPE_CHECKING, cast

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	from tyx.core.lists import ListItem
	import _tkinter
	import tyx.ui.editor.editing
	import tyx.ui.components.fragments
	import tyx.ui.components.folded
	import tyx.ui.workspace.view


from dataclasses import dataclass
from difflib import SequenceMatcher
from bisect import bisect_right
import re
import tkinter as tk

from tyx.core.word_navigation import word_offset
from tyx.ui.editor.highlighting import configure_tag
from tyx.ui.editor.formatting import DocumentFormatting
from tyx.ui.editor.scrolling import install_wheel_routing
from tyx.ui.editor.painting import ViewportPaint
from tyx.ui.editor.gutter import edited_line_starts
from tyx.ui.editor.tabulation import apply_tabs, tab_metrics, indent_columns, tab_options
from tyx.ui.editor.colors import palette, text_options


def changed_opcodes(before: Sequence[Hashable], after: Sequence[Hashable]) -> Iterator[tuple[str, int, int, int, int]]:
	"""Diff only the middle after trimming equal prefixes and suffixes.

	Most writing operations are a single insertion or deletion. Trimming keeps
	those updates linear even in long documents with repetitive prose.

	Parameters
	----------
	before : sequence
		Original view tokens to compare.
	after : sequence
		Updated view tokens to compare.

	Yields
	------
	tuple
		Diff opcode ``(kind, old_start, old_end, new_start, new_end)``.
	"""
	first, limit = 0, min(len(before), len(after))
	while first < limit and before[first] == after[first]:
		first += 1
	end_before, end_after = len(before), len(after)
	while end_before > first and end_after > first and before[end_before - 1] == after[end_after - 1]:
		end_before -= 1
		end_after -= 1
	if first:
		yield "equal", 0, first, 0, first
	for kind, a, b, c, d in SequenceMatcher(None, before[first:end_before], after[first:end_after], autojunk=False).get_opcodes():
		yield kind, a + first, b + first, c + first, d + first
	if end_before < len(before):
		yield "equal", end_before, len(before), end_after, len(after)


@dataclass
class Segment:
	start: int
	end: int
	first: str
	last: str
	object: bool = False


@dataclass
class ComponentView:
	span: Span
	widget: tk.Widget
	draft: bool


class WritingText(tk.Text):
	"""Translate Tk mutations into canonical document transactions.

	Components occupy one embedded-window position. Source-to-widget mappings
	ensure deletion, selection, clipboard operations, and undo operate on their
	complete Typst definitions rather than display placeholders.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	**kwargs : dict, optional
		Tk construction/configuration options forwarded to the underlying
		widget.
	"""

	def __init__(self, master: tk.Misc, app: tyx.ui.components.fragments.FragmentSession|tyx.ui.components.folded.ReadOnlyPreview|tyx.ui.workspace.view.DocumentTab, **kwargs: Any) -> None:
		"""Initialize the writing text.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		app : tyx.ui.components.fragments.FragmentSession | tyx.ui.components.folded.ReadOnlyPreview | tyx.ui.workspace.view.DocumentTab
			Application or editor controller that owns the operation.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		kwargs.setdefault("padx", 8)
		kwargs.setdefault("pady", 5)
		kwargs.setdefault("wrap", "word")
		for key, value in text_options(master, getattr(self, "folded_colors", False)).items(): kwargs.setdefault(key, value)
		super().__init__(master, undo=False, **kwargs)
		apply_tabs(self)
		self.app = app
		self.editor_session = app
		self.bind("<FocusIn>", lambda e: setattr(app.root_application, "last_session", app), add=True)
		self.segments = []
		self.equation_widgets = []
		self.figure_widgets = []
		self.command_widgets = []
		self._views = {}
		self._tokens = []
		self._source = ""
		self._display_source: list[str | tuple[str,int]] = []
		self._list_spacing: dict[int,tk.PhotoImage] = {}
		self._document = None
		self._next_view = 0
		self._projection_ready = False
		self._destroying = False
		self.viewport_paint = ViewportPaint(self)
		self.formatting=DocumentFormatting(self)
		self._wide_unicode = int(self.tk.call("string", "length", "😀")) == 1
		self._raw = self._w + "_original"
		self.tk.call("rename", self._w, self._raw)
		self.tk.createcommand(self._w, self._proxy)
		install_wheel_routing(self)
		self.bind("<<Copy>>", self.copy)
		self.bind("<<Cut>>", self.cut)
		self.bind("<<Paste>>", self.paste)
		self.bind("<<Undo>>", lambda e: self.app.undo())
		self.bind("<<Redo>>", lambda e: self.app.redo())
		self.bind("<Control-a>", self.select_all)
		self.bind("<Control-A>", self.select_all)
		self.bind("<F2>", self.edit_at_cursor)
		# Tk's grapheme navigation uses Text.get(), which omits embedded
		# windows. Explicit handlers keep positions aligned around equations.
		self.bind("<BackSpace>", lambda e: self.delete_key(-1))
		self.bind("<Delete>", lambda e: self.delete_key(1))
		for key, direction in (("Left", -1), ("Right", 1)):
			self.bind(f"<{key}>", lambda e, d=direction: self.move_key(d, bool(e.state & 1), bool(e.state & 4)))
			self.bind(f"<Shift-{key}>", lambda e, d=direction: self.move_key(d, True, bool(e.state & 4)))
			self.bind(f"<Control-{key}>", lambda e, d=direction: self.move_key(d, bool(e.state & 1), True))
			self.bind(f"<Control-Shift-{key}>", lambda e, d=direction: self.move_key(d, True, True))
		self.bind("<ButtonRelease-1>", lambda e: self.app.document_break_group())
		from tyx.ui.editor.spell_overlay import SpellOverlay
		self.spelling = SpellOverlay(self)
		from tyx.ui.editor.menu import EditorMenu
		EditorMenu(self, app)
		app.root_application.shortcuts.install(self)
		self.set_selection_anchor()
		if not getattr(app,"spell_readonly",False):
			from tyx.ui.editor.completion import LabelCompletion, LatexCompletion, EmojiCompletion
			if app.document.syntax=='typst':self.label_completion = LabelCompletion(self,app)
			self.completion = LatexCompletion(self)
			self.emoji_completion = EmojiCompletion(self)

	@property
	def projection_ready(self) -> bool:
		"""Return the projection ready for the writing text.

		Returns
		-------
		bool
			The projection ready for the writing text.
		"""
		return self._projection_ready and self._document is self.app.document and self._source == self.app.document.text

	def set_selection_anchor(self, index: str="insert") -> None:
		"""Create Tk's selection mark before class bindings attempt to read it.

		Tk may probe this mark inside Tcl catch, but a missing index raised by the
		Python text proxy can still surface as a callback exception.

		Parameters
		----------
		index : str, optional
			Tk text index at which the selection anchor is created. Defaults to
			``'insert'``.
		"""
		anchor = self.tk.call("::tk::TextAnchor", self._w)
		self.raw("mark", "set", anchor, index)

	def delete_key(self, direction: int) -> str:
		"""Delete the key.

		Parameters
		----------
		direction : int
			Direction of traversal, movement or replay.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		selection = self.selection()
		if selection:
			self.delete("sel.first", "sel.last")
		elif direction < 0 and self.compare("insert", ">", "1.0"):
			self.delete("insert-1c", "insert")
		elif direction > 0 and self.compare("insert", "<", "end-1c"):
			self.delete("insert", "insert+1c")
		self.see("insert")
		return "break"

	def move_key(self, direction: int, select: bool=False, word: bool=False) -> str:
		"""Move the key.

		Parameters
		----------
		direction : int
			Direction of traversal, movement or replay.
		select : bool, optional
			Whether to enable select for this operation.
		word : bool, optional
			Word to inspect, check or add to the dictionary.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.app.document_break_group()
		selection = self.selection()
		cursor = self.source_offset("insert")
		anchor = (selection[1] if cursor == selection[0] else selection[0]) if selection else cursor
		if selection and not select:
			offset = selection[0] if direction < 0 else selection[1]
		elif word:
			offset = word_offset(self.app.document.text,cursor,direction)
			for span in self.app.document.index.components:
				if span.start < offset < span.end and not self.app.source_mode.get():
					offset = span.start if direction < 0 else span.end
		else:
			offset = self.source_offset(f"insert{'-' if direction < 0 else '+'}1c")
		self.mark_set("insert", self.widget_index(offset))
		self.tag_remove("sel", "1.0", "end")
		if select:
			self.tag_add("sel", self.widget_index(min(anchor, offset)), self.widget_index(max(anchor, offset)))
		self.see("insert")
		return "break"

	def _native_call(self, *args: object) -> object:
		# Tcl's widget-command callback is a foreign, dynamically typed protocol.
		"""Return the native call for the writing text.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		object
			The native call for the writing text.
		"""
		return cast(object, self.tk.call(self._raw, *args))

	def raw(self, *args: object) -> str:
		"""Return the raw for the writing text.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		str
			The raw for the writing text.
		"""
		return str(self._native_call(*args))

	def raw_indices(self, *args: object) -> tuple[str, ...]:
		"""Return the raw indices for the writing text.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		tuple[str, ...]
			The raw indices for the writing text.
		"""
		return tuple(str(value) for value in self.tk.splitlist(self._native_call(*args)))

	def raw_line(self, index: str) -> tuple[int, int, int, int, int] | None:
		"""Return the raw line for the writing text.

		Parameters
		----------
		index : str
			Index identifying the requested item or source position.

		Returns
		-------
		tuple[int, int, int, int, int] | None
			The raw line for the writing text.
		"""
		values = self.tk.splitlist(self._native_call('dlineinfo', index))
		if not values: return None
		x, y, width, height, baseline = map(int, values)
		return x, y, width, height, baseline

	def component_views(self) -> tuple[ComponentView, ...]:
		"""Return the component views for the writing text.

		Returns
		-------
		tuple[ComponentView, ...]
			The component views for the writing text.
		"""
		return tuple(self._views.values())

	def preview_sources(self) -> Iterator[tyx.ui.editor.editing.ComponentController]:
		"""Preview the sources.

		Yields
		------
		tyx.ui.editor.editing.ComponentController
			Successive values produced by this traversal or managed operation.
		"""
		for view in self._views.values():
			yield from getattr(view.widget, 'preview_sessions', ())

	def destroy(self) -> None:
		"""Destroy the writing text and release its resources."""
		if self._destroying: return
		self._destroying = True
		if hasattr(self,'editor_menu'):self.editor_menu.close()
		if hasattr(self,"label_completion"):self.label_completion.hide()
		if hasattr(self,"completion"):self.completion.hide()
		if hasattr(self,"emoji_completion"):self.emoji_completion.hide()
		self._list_spacing.clear()
		self.formatting.close()
		self.spelling.close()
		self.viewport_paint.close()
		# Release Tk font handles on the GUI thread, even when controller
		# cycles are later collected by a background worker's Python thread.
		if hasattr(self, "command_font"):
			del self.command_font
		if self.tk.call("info", "commands", self._w):
			self.tk.deletecommand(self._w)
		super().destroy()

	def _refresh_segment_lookup(self) -> None:
		"""Refresh the segment lookup."""
		self._segment_starts = [segment.start for segment in self.segments]
		self._segment_positions = [tuple(map(int, str(segment.first).split('.'))) for segment in self.segments]
		source = self.app.document.text
		if getattr(self,'_mapped_source',None) is not source:
			change = self.app.document.last_edit
			if change is not None and change[0] is getattr(self,'_mapped_source',None) and change[1] is source and len(change[2])==1:
				self._source_line_starts = edited_line_starts(self._source_line_starts,*change[2][0])
			else:
				self._source_line_starts = [0]+[match.end() for match in re.finditer('\n',source)]
			self._mapped_source = source
		self._segment_source_rows = [bisect_right(self._source_line_starts,segment.start)-1 for segment in self.segments]

	def source_offset(self, index: _tkinter.Tcl_Obj|str) -> int:
		"""Return the source offset for the writing text.

		Parameters
		----------
		index : _tkinter.Tcl_Obj | str
			Index identifying the requested item or source position.

		Returns
		-------
		int
			The source offset for the writing text.
		"""
		position = str(self.raw('index', index))
		key = tuple(map(int, position.split('.')))
		row = bisect_right(getattr(self, '_segment_positions', ()), key)-1
		if row < 0: return 0
		segment = self.segments[row]
		if segment.object:
			return segment.end if key >= tuple(map(int,str(segment.last).split('.'))) else segment.start
		# Transparent list spacers occupy one source character, like their space.
		images=self.raw_indices('dump','-image',segment.first,position) if self._list_spacing else ()
		return min(segment.end, segment.start+len(self.raw('get', segment.first, position))+len(images)//3)

	def widget_index(self, offset: int) -> str:
		"""Return the widget index for the writing text.

		Parameters
		----------
		offset : int
			Python character offset in the source text.

		Returns
		-------
		str
			The widget index for the writing text.
		"""
		row = bisect_right(getattr(self, '_segment_starts', ()), offset)-1
		if row >= 0:
			segment = self.segments[row]
			if offset < segment.end:
				if segment.object: return segment.first
				source_row=bisect_right(self._source_line_starts,offset)-1
				first_row,first_column=self._segment_positions[row]
				rows=source_row-self._segment_source_rows[row]
				start=segment.start if rows==0 else self._source_line_starts[source_row]
				prefix=self._source[start:offset]
				length=len(prefix) if self._wide_unicode else int(self.tk.call('string','length',prefix))
				return f'{first_row+rows}.{length+(first_column if rows==0 else 0)}'
		return str(self.raw('index', 'end-1c'))

	def selection(self) -> tuple[int, int] | None:
		"""Return the selection for the writing text.

		Returns
		-------
		tuple[int, int] | None
			The selection for the writing text.
		"""
		ranges = self.raw_indices("tag", "ranges", "sel")
		if ranges:
			return self.source_offset(ranges[0]), self.source_offset(ranges[1])
		return None

	def viewport_origin(self) -> tuple[str, tuple[int, int] | None]:
		"""Compare visible position, not fractions affected by document reflow.

		Returns
		-------
		tuple
			Top visible Tk index and its display-line position, when available.
		"""
		index = str(self.raw('index','@0,0'))
		line = self.raw_line(index)
		return index,(line[0], line[1]) if line else None

	def _proxy(self, command: str, *args: str) -> object:
		"""Dispatch a Tk text operation through the source projection.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.
		*args : tuple, optional
			Additional positional values supplied by the caller.

		Returns
		-------
		object
			Value produced by the requested operation.
		"""
		if self._destroying: return ""
		get_args=args[1:] if args and args[0] in ('-displaychars','--') else args
		if command=='get' and self._list_spacing and 1<=len(get_args)<=2 and not get_args[0].startswith('-'):
			# Keep native text consumers and Tk selection bindings source preserving.
			last=get_args[1] if len(get_args)==2 else f'{get_args[0]}+1c'
			dump=self.raw_indices('dump','-text','-image',get_args[0],last)
			return ''.join(value if kind=='text' else self._source[self.source_offset(index):self.source_offset(index)+1] for kind,value,index in zip(dump[::3],dump[1::3],dump[2::3]))
		moving = (command in ("yview", "xview", "see") and bool(args)) or (command == "scan" and args and args[0] == "dragto")
		if moving:
			before = self.viewport_origin()
			result = self._native_call(command, *args)
			if before != self.viewport_origin():
				self.viewport_paint.request()
				if hasattr(self, "spelling"): self.spelling.schedule_paint()
			return result
		if command not in ("insert", "delete", "replace"):
			result = self._native_call(command, *args)
			# Padding/font changes can move glyphs without resizing the Text window.
			configuring = command == 'configure' and len(args) >= 2
			tag_style = command == 'tag' and len(args) >= 3 and args[0] == 'configure'
			if (configuring or tag_style) and hasattr(self, 'spelling'):
				self.spelling.schedule_paint()
			return result
		if self.app.document.read_only:return ''
		if self.app.draft is not None or self.app.other_view_draft() is not None:
			self.app.status.set("Apply or cancel the component edit before editing the surrounding text.")
			return ""
		self.app.root_application.last_session = self.app
		cursor = self.source_offset("insert")
		if command == "insert":
			start = end = self.source_offset(args[0])
			value = "".join(str(args[i]) for i in range(1, len(args), 2))
		elif command == "replace":
			start, end = self.source_offset(args[0]), self.source_offset(args[1])
			value = str(args[2])
		else:
			# Tk's class bindings delete one range at a time. Support explicit
			# multi-range calls too, with one model transaction.
			edits = []
			for i in range(0, len(args), 2):
				first = args[i]
				last = args[i + 1] if i + 1 < len(args) else f"{self.raw('index', first)}+1c"
				a, b = self.source_offset(first), self.source_offset(last)
				if a < b:
					edits.append((a, b, ""))
			if edits:
				self.app.document.replace_many(edits, cursor, group="delete")
				self.app.changed(min(e[0] for e in edits))
			return ""
		self.app.document.replace(start, end, value, cursor, group="typing")
		self.app.changed(start + len(value))
		return ""

	def project(self, cursor: int=0) -> bool:
		"""Expose readiness only after the complete source projection is installed.

		Parameters
		----------
		cursor : int, optional
			Source offset used to restore the insertion cursor after the
			operation. Defaults to ``0``.

		Returns
		-------
		bool
			Whether the projection used the incremental prose-only path.
		"""
		self._projection_ready = False
		fast = self._project_prose(cursor)
		if not fast: self._project(cursor)
		self._projection_ready = True
		if hasattr(self, "spelling"): self.spelling.schedule()
		return fast

	def _project_prose(self, cursor: int) -> bool:
		"""Patch ordinary prose without retokenizing or restyling the document.

		Parameters
		----------
		cursor : int
			Source offset used to restore the insertion cursor after the
			operation.

		Returns
		-------
		bool
			Whether the ordinary prose edit could be installed without a full
			projection.
		"""
		document = self.app.document
		change = document.last_edit
		if self._document is not document or not document.plain_edit or change is None or change[0] is not self._source or change[1] is not document.text:
			return False
		if getattr(self, '_projected_source_mode', None) != self.app.source_mode.get(): return False
		before, after, edits = change
		a, b, value = edits[0]
		# Identifier edits can move both the display tab and hanging margin.
		if any(item.line_start <= b and a <= (item.term.end+2 if item.term else item.marker.end+1) for item in document.index.list_items):
			return False
		if '\n' in value and before[a:a+1] not in ('','\n') and not self.app.source_mode.get() and any(item.line_start <= a <= item.line_end for item in document.index.list_items):
			# Splitting a list's body can change continuation membership/margins.
			return False
		first=self.widget_index(a)
		last=first if a==b else self.widget_index(b)
		line, column = map(int, first.split('.'))
		end_line,end_column = map(int,last.split('.'))
		added_lines=value.count('\n')
		tail=value.rsplit('\n',1)[-1]
		new_line=line+added_lines
		new_column=int(self.tk.call('string','length',tail))+(column if not added_lines else 0)
		line_delta=new_line-end_line
		delta = len(value)-(b-a)
		self.raw('delete', first, last)
		self.raw('insert', first, value)
		def widget_position(index: str, keep: bool=False) -> str:
			"""Return the widget position for the project prose.

			Parameters
			----------
			index : str
				Index identifying the requested item or source position.
			keep : bool, optional
				Whether to enable keep for this operation.

			Returns
			-------
			str
				The widget position for the project prose.
			"""
			row, col = map(int, str(index).split('.'))
			if keep or (row,col)<(end_line,end_column):return index
			return f'{new_line}.{new_column+col-end_column}' if row==end_line else f'{row+line_delta}.{col}'
		for segment in self.segments:
			contains = not segment.object and segment.start <= a and b <= segment.end
			segment.first = widget_position(segment.first, contains)
			segment.last = widget_position(segment.last, segment.end <= a and not contains)
			if contains: segment.end += delta
			elif segment.start >= b:
				segment.start += delta; segment.end += delta
		self._refresh_segment_lookup()
		components = document.index.components if not self.app.source_mode.get() else []
		for view, span in zip(self._views.values(), components):
			view.span = span; view.widget.source_span = span
		self._source = after
		self._display_source[a:b] = value
		# Materialize the token sequence only when a later structural edit needs it.
		self._tokens = None
		self.raw('tag', 'remove', 'sel', '1.0', 'end')
		self.raw('mark', 'set', 'insert', self.widget_index(cursor))
		if value and document.code_edit is None:
			for tag in ('typst_command', 'typst_label', 'heading', 'list_marker', 'definition_term', 'raw_inline', 'raw_block', 'comment'):
				self.raw('tag', 'remove', tag, first, f'{first}+{self.tk.call("string", "length", value)}c')
		if document.code_edit is not None or self.formatting.timer is not None:self.formatting.request()
		self.set_selection_anchor()
		self.event_generate('<<ProjectionChanged>>', when='tail')
		return True

	def _project(self, cursor: int=0) -> None:
		"""Patch changed view ranges while retaining untouched equation windows.

		Equal source ranges carry equation identities across offset changes. The
		view diff never deletes or reinserts a retained window, so neither its
		image nor its render request changes while surrounding prose is edited.

		Parameters
		----------
		cursor : int, optional
			Source offset used to restore the insertion cursor after the
			operation. Defaults to ``0``.
		"""
		change=self.app.document.last_edit
		source_changed=self._source is not self.app.document.text
		mode_changed=getattr(self,'_projected_source_mode',None)!=self.app.source_mode.get()
		replace_all=self._document is not self.app.document or mode_changed
		anchors=None
		if self._document is self.app.document and change is not None and change[0] is self._source and change[1] is self.app.document.text and len(change[2])==1:
			anchors=self.spelling.source_anchors(self._source)
		if not replace_all:self._restore_projection_tokens()
		self._projected_source_mode = self.app.source_mode.get()
		view = self.yview()
		text = self.app.document.text
		display, spacing_widths = self._projection_display(text)
		components = list(self.app.document.index.components) if not self.app.source_mode.get() else []
		reusable = self._reusable_components(text, replace_all)
		views, tokens = self._component_tokens(display, components, reusable)
		self._patch_projection(tokens, views, replace_all)
		self._views, self._tokens = views, tokens
		self._source, self._document = text, self.app.document
		self._display_source = display
		self._refresh_projected_components(views)
		self._map_segments(tokens, views)
		for width in self._list_spacing.keys()-spacing_widths:del self._list_spacing[width]
		if anchors is not None:self.spelling.restore_source_anchors(anchors,change[2][0])
		self.raw("tag", "remove", "sel", "1.0", "end")
		self.raw("mark", "set", "insert", self.widget_index(cursor))
		if view:
			self.yview_moveto(view[0])
		self.formatting.request(immediate=replace_all or not source_changed)
		self.set_selection_anchor()
		self.event_generate("<<ProjectionChanged>>", when="tail")

	def _restore_projection_tokens(self) -> None:
		"""Reconstruct old tokens only when their cached list was discarded.
		"""
		if self._tokens is None:
			self._tokens = []
			previous = 0
			for identity, view in self._views.items():
				self._tokens.extend(self._display_source[previous:view.span.start])
				self._tokens.append(('component', identity))
				previous = view.span.end
			self._tokens.extend(self._display_source[previous:])

	def _projection_display(self, text: str) -> tuple[list[str | tuple[str, int]], set[int]]:
		"""Prepare display tokens and list-spacing resources.

		Parameters
		----------
		text : str
			Canonical source text for the new projection.

		Returns
		-------
		tuple[list[str | tuple[str, int]], set[int]]
			Projection data for the next update stage.
		"""
		display: list[str | tuple[str,int]] = list(text)
		spacing_widths=set()
		items=self.app.document.index.list_items if not self.app.source_mode.get() else ()
		if items:
			tab_pixels,space_pixels=tab_metrics(self)
			for item in items:
				separator,gap,_ = self._list_layout(item,tab_pixels,space_pixels)
				if text[separator:separator+1] in (' ','\t'):
					display[separator] = ('separator',gap)
					self._spacing_image(gap);spacing_widths.add(gap)
		return display, spacing_widths

	def _reusable_components(self, text: str, replace_all: bool) -> dict[tuple[int, int], int]:
		"""Match existing component identities to unchanged source ranges.

		Parameters
		----------
		text : str
			Updated canonical source text.
		replace_all : bool
			Whether this representation requires a full replacement.

		Returns
		-------
		dict[tuple[int, int], int]
			Projection data for the next update stage.
		"""
		reusable = {}
		if not replace_all and self._views:
			blocks = [(a, c, b - a) for kind, a, b, c, d in changed_opcodes(self._source, text) if kind == "equal"]
			for identity, old in self._views.items():
				for a, b, size in blocks:
					if a <= old.span.start and old.span.end <= a + size:
						reusable[(b + old.span.start - a, b + old.span.end - a)] = identity
						break
		return reusable

	def _component_tokens(self, display: list[str | tuple[str, int]], components: list[Span], reusable: dict[tuple[int, int], int]) -> tuple[dict[int, ComponentView], list[str | tuple[str, int]]]:
		"""Build component tokens while retaining reusable native widgets.

		Parameters
		----------
		display : list
			Source characters and list separator tokens.
		components : list of Span
			Components in source order.
		reusable : dict
			Updated component spans mapped to retained identities.

		Returns
		-------
		tuple[dict[int, ComponentView], list[str | tuple[str, int]]]
			Projection data for the next update stage.
		"""
		if not components:return {},display.copy()
		views, tokens = {}, []
		previous = 0
		for span in components:
			tokens.extend(display[previous:span.start])
			identity = reusable.get((span.start, span.end))
			old = self._views.get(identity)
			want_draft = self.app.editing_span == span or (self.app.draft is not None and self.app.draft.span == span)
			if old is None or old.draft != want_draft:
				identity = self._next_view
				self._next_view += 1
				widget = self.app.make_component(self,span)
				old = ComponentView(span, widget, want_draft)
			old.span = span
			old.widget.source_span = span
			views[identity] = old
			tokens.append(("component", identity))
			previous = span.end
		tokens.extend(display[previous:])
		return views, tokens

	def _patch_projection(self, tokens: list[str | tuple[str, int]], views: dict[int, ComponentView], replace_all: bool) -> None:
		"""Patch native text after disposing only obsolete components.

		Parameters
		----------
		tokens : list
			New display token sequence.
		views : dict
			Components retained or constructed for the new projection.
		replace_all : bool
			Whether to bypass incremental diffing.
		"""
		# Separate documents share no component identities. Diffing their prose
		# can be quadratic and serves no purpose when replacing the whole view.
		# Switching representations is a known whole-view replacement. A character
		# diff between raw math and placeholder tokens is both unnecessary and
		# quadratic for documents containing repeated prose/equations.
		if not replace_all:
			old_offsets=self._token_offsets(self._tokens)
			patches=list(changed_opcodes(self._tokens,tokens))
		# Text.delete destroys embedded native windows immediately. Dispose their
		# Python controllers first, while spell marks and child commands exist.
		# Destroying a window leaves its one-character Text segment in place,
		# so the patch offsets computed above remain valid.
		for identity, old in self._views.items():
			if identity not in views:
				old.widget.destroy()
		if replace_all:
			self.raw('delete','1.0','end')
			self._insert_tokens('1.0',tokens,views)
		else:
			for kind, a, b, c, d in reversed(patches):
				if kind == "equal":
					continue
				first = self.raw("index", f"1.0+{old_offsets[a]}c")
				last = self.raw("index", f"1.0+{old_offsets[b]}c")
				self.raw("delete", first, last)
				self._insert_tokens(first, tokens[c:d], views)

	def _refresh_projected_components(self, views: dict[int, ComponentView]) -> None:
		"""Refresh component preview bindings after installing the projection.

		Parameters
		----------
		views : dict
			Installed components keyed by identity.
		"""
		self.equation_widgets = [v.widget for v in views.values() if v.span.kind == "equation"]
		self.figure_widgets = [v.widget for v in views.values() if v.span.kind == "figure"]
		self.command_widgets = [v.widget for v in views.values() if v.span.kind == "custom_command"]
		blocks = {block.span.start: block for block in (*self.app.document.index.figures, *self.app.document.index.custom_commands)}
		for v in views.values():
			if v.span.kind in ('figure', 'custom_command') and not v.draft:v.widget.refresh_preview(blocks[v.span.start])
		self.app.preview_bindings = [v.widget.preview_binding for v in views.values() if hasattr(v.widget, 'preview_binding') and not v.draft]
		self.app.requests = [v.widget.render_request for v in views.values() if hasattr(v.widget, 'preview_binding') and not v.draft and not v.widget.preview_binding.populated]

	def decorate_lists(self) -> None:
		"""Style list identifiers and align continuation lines to tab-based margins."""
		for tag in self.tag_names():
			if str(tag).startswith('list_wrap_'): self.tag_delete(tag)
		for tag in ('list_marker','definition_term'):
			configure_tag(self,tag,font=self.app.document_tab.fonts['strong'],foreground=palette(self)['lists'],**tab_options(self,self.app.document_tab.fonts['strong']))
			self.tag_remove(tag,'1.0','end')
		items=self.app.document.index.list_items if not self.app.source_mode.get() else ()
		if items:
			tab_pixels,space_pixels = tab_metrics(self)
			for item in items:
				# Folded blocks style their own fragments; leave their placeholders alone.
				if any(view.span.start<=item.marker.start<view.span.end for view in self._views.values()):
					continue
				if self.app.document.text[item.marker.start:item.marker.end] in ('-','+'):
					self.tag_add('list_marker',self.widget_index(item.marker.start),self.widget_index(item.marker.end))
				if item.term:
					self.tag_add('list_marker',self.widget_index(item.marker.start),self.widget_index(item.marker.end))
					self.tag_add('definition_term',self.widget_index(item.term.start),self.widget_index(item.term.end+1))
				start,end=item.line_start,item.line_end
				separator,gap,continuation=self._list_layout(item,tab_pixels,space_pixels)
				if self.app.document.text[separator:separator+1] in (' ','\t'):
					self.raw('image','configure',self.widget_index(separator),'-image',self._spacing_image(gap))
					if self._display_source[separator]!=('separator',gap):
						self._display_source[separator]=('separator',gap)
						self._tokens=None
				while start<=end:
					line=self.app.document.text[start:end]
					prefix=line[:len(line)-len(line.lstrip(' \t'))]
					width=indent_columns(prefix,tab_pixels,space_pixels)
					width=width+tab_pixels if item.term else max(width,continuation)
					tag=f'list_wrap_{start}'
					self.tag_configure(tag,lmargin1=0,lmargin2=width)
					self.tag_add(tag,self.widget_index(start),self.widget_index(end))
					self.tag_raise(tag)
					if end>=item.scope[1] or self.app.document.text[end:end+1]!='\n': break
					start=end+1
					next_end=self.app.document.text.find('\n',start,item.scope[1])
					end=item.scope[1] if next_end<0 else next_end
					following=self.app.document.text[start:end]
					margin=following[:len(following)-len(following.lstrip(' \t'))]
					if following.strip() and indent_columns(margin,tab_pixels,space_pixels)<=indent_columns(self.app.document.text[item.line_start:item.marker.start],tab_pixels,space_pixels): break
		for tag in ('raw_inline','raw_block','comment'):
			if tag in self.tag_names(): self.tag_raise(tag)
		self.tag_raise('sel')
		# Source edits/zoom can change indentation even when Text's width is stable.
		for view in self._views.values():
			callback=getattr(view.widget,'schedule_layout',None) or getattr(view.widget,'schedule_resize',None)
			if callback is not None: callback()

	def _spacing_image(self, width: int) -> tk.PhotoImage:
		"""Cache a transparent spacer with an exact pixel advance.

		Parameters
		----------
		width : int
			Horizontal advance in pixels.

		Returns
		-------
		tkinter.PhotoImage
			Transparent, one-pixel-high image owned by this editor.
		"""
		if width not in self._list_spacing:
			self._list_spacing[width]=tk.PhotoImage(master=self,width=width,height=1)
		return self._list_spacing[width]

	def _list_layout(self, item: ListItem, interval: int, space: int) -> tuple[int,int,float]:
		"""Measure an identifier and its following tab-stop advance.

		Parameters
		----------
		item : ListItem
			Recognized list item in this editor's source.
		interval : int
			Configured tab width in pixels.
		space : int
			Body-font space advance in pixels.

		Returns
		-------
		tuple of int, int, float
			Separator source offset, spacer width and continuation margin.
		"""
		source=self.app.document.text
		indent=indent_columns(source[item.line_start:item.marker.start],interval,space)
		position=indent
		fonts=self.app.document_tab.fonts
		separator=item.term.end+1 if item.term else item.marker.end
		pieces=[(item.marker.start,item.marker.end,'strong' if item.term or item.kind=='bullet' or source[item.marker.start:item.marker.end]=='+' else 'text')]
		if item.term:
			pieces.extend([(item.marker.end,item.term.start,'text'),(item.term.start,separator,'strong')])
		for start,end,face in pieces:
			for i,run in enumerate(source[start:end].split('\t')):
				if i:position=(position//interval+1)*interval
				position+=fonts[face].measure(run)
		target=(position//interval+1)*interval
		return separator,int(target-position),indent+interval if item.term else target

	def _token_offsets(self, tokens: list[str | tuple[str, int]]) -> list[int]:
		"""Return the token offsets for the writing text.

		Parameters
		----------
		tokens : list[str | tuple[str, int]]
			Ordered lexical tokens to inspect or translate.

		Returns
		-------
		list[int]
			The token offsets for the writing text.
		"""
		offsets = [0]
		for token in tokens:
			width = 1 if isinstance(token, tuple) or self._wide_unicode else (2 if ord(token) > 0xffff else 1)
			offsets.append(offsets[-1] + width)
		return offsets

	def _insert_tokens(self, first: _tkinter.Tcl_Obj|str, tokens: list[str | tuple[str, int]], views: dict[int, ComponentView]) -> None:
		"""Insert the tokens.

		Parameters
		----------
		first : _tkinter.Tcl_Obj | str
			First value or interval in the operation.
		tokens : list[str | tuple[str, int]]
			Ordered lexical tokens to inspect or translate.
		views : dict[int, ComponentView]
			Views used by this operation.
		"""
		if not views and not self._list_spacing:
			if tokens:self.raw('insert',first,''.join(tokens))
			return
		self.raw("mark", "set", "writer_patch", first)
		self.raw("mark", "gravity", "writer_patch", "right")
		buffer = []
		for token in [*tokens, None]:
			if isinstance(token, str):
				buffer.append(token)
				continue
			if buffer:
				self.raw("insert", "writer_patch", "".join(buffer))
				buffer.clear()
			if token is not None and token[0]=='separator':
				self.raw('image','create','writer_patch','-image',self._spacing_image(token[1]),'-align','baseline')
			elif token is not None:
				self.raw("window", "create", "writer_patch", "-window", views[token[1]].widget, "-align", "center", "-padx", 2, "-pady", 2)
		self.raw("mark", "unset", "writer_patch")

	def _map_segments(self, tokens: list[str | tuple[str, int]], views: dict[int, ComponentView]) -> None:
		"""Map the segments.

		Parameters
		----------
		tokens : list[str | tuple[str, int]]
			Ordered lexical tokens to inspect or translate.
		views : dict[int, ComponentView]
			Views used by this operation.
		"""
		self.segments.clear()
		if not views:
			if tokens:self.segments.append(Segment(0,len(self.app.document.text),'1.0',self.raw('index','end-1c')))
			self._refresh_segment_lookup()
			return
		offsets = self._token_offsets(tokens)
		start = source = previous_offset = 0
		position = '1.0'
		for i, token in enumerate(tokens):
			if isinstance(token, str) or token[0]=='separator': continue
			span = views[token[1]].span
			first = self.raw('index', f'{position}+{offsets[i]-previous_offset}c')
			last = self.raw('index', f'{first}+1c')
			if start < i: self.segments.append(Segment(source, span.start, position, first))
			self.segments.append(Segment(span.start, span.end, first, last, True))
			start, source = i+1, span.end
			position, previous_offset = last, offsets[i+1]
		if start < len(tokens):
			self.segments.append(Segment(source, len(self.app.document.text), position, self.raw('index', 'end-1c')))
		self._refresh_segment_lookup()

	def select_all(self, event: tk.Event | None=None) -> str:
		"""Select the all.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.tag_add("sel", "1.0", "end-1c")
		return "break"

	def copy(self, event: tk.Event | None=None) -> str:
		"""Copy the writing text.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		selection = self.selection()
		if selection:
			self.clipboard_clear()
			self.clipboard_append(self.app.document.text[slice(*selection)])
		return "break"

	def cut(self, event: tk.Event | None=None) -> str:
		"""Return the cut for the writing text.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The cut for the writing text.
		"""
		selection = self.selection()
		self.copy()
		if selection and self.app.draft is None and self.app.other_view_draft() is None:
			self.app.document.replace(*selection, "", self.source_offset("insert"))
			self.app.changed(selection[0])
		return "break"

	def paste(self, event: tk.Event | None=None) -> str:
		"""Paste the writing text.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.app.draft is not None or self.app.other_view_draft() is not None:
			return "break"
		try:
			value = self.clipboard_get()
		except tk.TclError:
			return "break"
		cursor = self.source_offset("insert")
		start, end = self.selection() or (cursor, cursor)
		self.app.document.replace(start, end, value, cursor)
		self.app.changed(start + len(value))
		return "break"

	def edit_at_cursor(self, event: tk.Event | None=None) -> str:
		"""Edit the at cursor.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		cursor = self.source_offset("insert")
		if self.app.source_mode.get():
			self.app.source_mode.set(False)
			self.app.changed(cursor)
		for span in self.app.document.index.components:
			if span.start <= cursor <= span.end:
				self.app.open_component(span)
				break
		return "break"
