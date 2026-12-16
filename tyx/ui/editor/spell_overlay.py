"""Debounced spelling with persistent, source-anchored squiggle overlays."""
from __future__ import annotations
from tyx.ui.completion_dispatch import watch_completion
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText
	import _tkinter
	import types


from bisect import bisect_right
from dataclasses import dataclass
from threading import Event
import tkinter as tk

from tyx.ui.editor.scrolling import install_wheel_routing
from tyx.ui.editor.colors import palette
from tyx.core.spell_regions import merge_ranges, move_ranges, words_covering, edited_words, eligibility_changes, intersect_prose


@dataclass
class MarkedWord:
	identity: int
	first: str
	last: str
	word: str
	suggestions: list[str]


class SpellOverlay:
	"""Debounce spelling checks while retaining marks and canvas objects.

	Check after a quiet interval; retain unchanged canvas and text-mark
	objects.

	Parameters
	----------
	editor : WritingText
		Document editor providing source-to-widget position mapping.
	"""

	DELAY_MS = 700

	def __init__(self, editor: WritingText) -> None:
		"""Initialize the spell overlay.

		Parameters
		----------
		editor : WritingText
			Text editor that owns the source-to-display projection.
		"""
		self.editor = editor
		self.root = editor.app.root_application
		self.timer = self.paint_timer = self.poll_timer = self.add_timer = None
		self.future = self.cancel_event = None
		self.snapshot = None
		self.document = None
		self.language = ''
		self.records = {}
		self.mark_records = {}
		self.drawings = {}
		self.next_identity = 0
		self.menu = None
		self.scheduled_state = None
		self.closed = False
		self.pending_ranges = None
		self.base_prose = []
		self.request_ranges = None
		# Canvas children repaint themselves on Expose. Rebuilding them on an
		# editor Expose creates a redraw feedback loop and visible flashing.
		editor.bind('<Configure>', lambda e: self.schedule_paint(), add=True)

	@property
	def canvases(self) -> list[tk.Canvas]:
		"""Return the canvases for the spell overlay.

		Returns
		-------
		list[tk.Canvas]
			The canvases for the spell overlay.
		"""
		return list(self.drawings.values())

	@property
	def mistakes(self) -> list[tuple[int, int, str, list[str]]]:
		"""Return the mistakes for the spell overlay.

		Returns
		-------
		list[tuple[int, int, str, list[str]]]
			The mistakes for the spell overlay.
		"""
		return [item for record in self.records.values() if (item := self.current_item(record)) is not None]

	def enabled(self) -> bool:
		"""Return the enabled for the spell overlay.

		Returns
		-------
		bool
			The enabled for the spell overlay.
		"""
		return not self.closed and self.root.spell_enabled.get() and bool(self.root.spell_language) and not getattr(self.editor.app, 'spell_readonly', False)

	def stop_request(self) -> None:
		"""Stop the request."""
		if self.cancel_event is not None:
			self.cancel_event.set()
		if self.future is not None:
			self.future.cancel()
		self.future = self.cancel_event = None
		if self.poll_timer is not None:
			self.editor.after_cancel(self.poll_timer)
			self.poll_timer = None

	def source_anchors(self,before: str) -> list[tuple[MarkedWord, int, int]]:
		"""Capture misspelling positions before a structural projection diff.

		Repeated text can make the view diff retain a different occurrence than the
		actual source edit. Native marks alone cannot distinguish those
		occurrences. The ordinary prose fast path needs no capture or record scan.

		Parameters
		----------
		before : str
			Source buffer whose current misspelling marks are being captured.

		Returns
		-------
		list of tuple
			Existing misspelling records paired with their original source
			start/end offsets.
		"""
		anchors=[]
		for record in self.records.values():
			a,b=self.editor.source_offset(record.first),self.editor.source_offset(record.last)
			if before[a:b]==record.word:anchors.append((record,a,b))
		return anchors

	def restore_source_anchors(self,anchors: list[tuple[MarkedWord, int, int]],edit: tuple[int, int, str]) -> None:
		"""Restore the source anchors.

		Parameters
		----------
		anchors : list[tuple[MarkedWord, int, int]]
			Anchors used by this operation.
		edit : tuple[int, int, str]
			Edit used by this operation.
		"""
		start,end,value=edit;delta=len(value)-(end-start)
		def first(x: int) -> int:
			"""Return the first for the restore source anchors.

			Parameters
			----------
			x : int
				Horizontal position in the coordinate system of the operation.

			Returns
			-------
			int
				The first for the restore source anchors.
			"""
			return x if x<start else x+delta if x>=end else start
		def last(x: int) -> int:
			"""Return the last for the restore source anchors.

			Parameters
			----------
			x : int
				Horizontal position in the coordinate system of the operation.

			Returns
			-------
			int
				The last for the restore source anchors.
			"""
			return x if x<=start else x+delta if x>=end else start+len(value)
		retained={record.identity for record,a,b in anchors}
		for identity in self.records.keys()-retained:
			record=self.records.pop(identity)
			self.editor.mark_unset(record.first,record.last)
			self.mark_records.pop(record.first,None);self.mark_records.pop(record.last,None)
		for record,a,b in anchors:
			self.editor.mark_set(record.first,self.editor.widget_index(first(a)))
			self.editor.mark_set(record.last,self.editor.widget_index(last(b)))

	def schedule(self, force: bool=False) -> None:
		"""Replace the pending timer after an edit without clearing valid results.

		Parameters
		----------
		force : bool, optional
			Bypass the normal debounce delay and schedule an immediate check.
			Defaults to ``False``.
		"""
		if self.closed:
			return
		document = self.editor.app.document
		state = (document, document.text, self.root.spell_language, self.enabled(), self.editor.app.source_mode.get())
		if not force and self.scheduled_state == state:
			self.schedule_paint()
			return
		previous = self.scheduled_state
		if force or document is not self.document or self.language != self.root.spell_language or not self.enabled() or previous is not None and previous[4] != state[4]:
			self.pending_ranges = None
		elif previous is not None and previous[1] is not document.text and self.pending_ranges is not None:
			change = document.last_edit
			if change is None or change[0] is not previous[1] or change[1] is not document.text or len(change[2]) != 1:
				self.pending_ranges = None
			else:
				before, after, edits = change
				for a, b, value in sorted(edits, reverse=True):
					self.pending_ranges = move_ranges(self.pending_ranges, a, b, value)
					self.base_prose = move_ranges(self.base_prose, a, b, value)
					self.pending_ranges.extend(edited_words(before,after,a,b,value))
				self.pending_ranges = merge_ranges(self.pending_ranges)
		self.scheduled_state = state
		if self.timer is not None:
			self.editor.after_cancel(self.timer)
		self.timer = None
		self.stop_request()
		if document is not self.document or self.language != self.root.spell_language or not self.enabled():
			self.clear()
		self.document = document
		self.language = self.root.spell_language
		# Marks follow the prose patch or the structural projection's source anchors.
		self.schedule_paint()
		if self.enabled():
			self.timer = self.editor.after(self.DELAY_MS, self.check)

	def check(self) -> None:
		"""Capture immutable input only; word extraction also runs off the UI thread."""
		if self.closed: return
		self.timer = None
		if not self.enabled():
			return
		self.snapshot = self.editor.app.document.text
		self.cancel_event = Event()
		hidden = tuple((view.span.start, view.span.end) for view in self.editor._views.values())
		prose = self.editor.app.document.index.prose_ranges
		if self.pending_ranges is None:
			self.request_ranges = None
			selected = prose
		else:
			changed_context = eligibility_changes(self.base_prose, [(span.start, span.end) for span in prose])
			self.request_ranges = words_covering(self.snapshot, self.pending_ranges+changed_context)
			selected = intersect_prose(prose, self.request_ranges)
		self.future = self.root.spell_service.request_document(
			self.language, self.snapshot, tuple(selected), hidden, self.cancel_event)
		watch_completion(self.editor,self.future,self.poll)

	def poll(self, completed) -> None:
		"""Collect completed spell overlay work and dispatch pending results."""
		if self.closed: return
		self.poll_timer = None
		if self.future is None:
			return
		if completed is not self.future:return
		future = self.future
		self.future = None
		if future.cancelled():
			return
		try:
			items = future.result()
		except Exception as error:
			self.root.status.set(f'Spell check: {error}')
			return
		if self.snapshot != self.editor.app.document.text or self.document is not self.editor.app.document or self.language != self.root.spell_language or not self.enabled():
			return
		if self.request_ranges is None:
			recheck = set(self.records)
		else:
			recheck = set()
			for a, b in self.request_ranges:
				first, last = self.editor.widget_index(a), self.editor.widget_index(b)
				candidates = {self.mark_records[name].identity for kind, name, position in self.editor.dump(first, f'{last}+1c', mark=True) if name in self.mark_records}
				for identity in candidates:
					record=self.records[identity]
					if (self.editor.compare(record.first,'<',last) and self.editor.compare(record.last,'>',first)
						or self.editor.compare(record.first,'>=',record.last)):
						recheck.add(identity)
		old = {item[:3]: record for identity, record in self.records.items() if identity in recheck and (item := self.current_item(record)) is not None}
		records = {identity: record for identity, record in self.records.items() if identity not in recheck}
		for a, b, word, suggestions in items:
			record = old.get((a, b, word))
			if record is None:
				identity = self.next_identity
				self.next_identity += 1
				first, last = f'spell_{id(self)}_{identity}_a', f'spell_{id(self)}_{identity}_b'
				self.editor.mark_set(first, self.editor.widget_index(a))
				self.editor.mark_set(last, self.editor.widget_index(b))
				self.editor.mark_gravity(first, 'right')
				self.editor.mark_gravity(last, 'left')
				record = MarkedWord(identity, first, last, word, suggestions)
			record.suggestions = suggestions
			records[record.identity] = record
		for identity, record in self.records.items():
			if identity not in records:
				self.editor.mark_unset(record.first, record.last)
		self.pending_ranges = []
		self.base_prose = [(span.start, span.end) for span in self.editor.app.document.index.prose_ranges]
		self.records = records
		self.mark_records = {mark: record for record in records.values() for mark in (record.first, record.last)}
		self.schedule_paint()

	def current_item(self, record: MarkedWord) -> tuple[int, int, str, list[str]] | None:
		"""Return the current item for the spell overlay.

		Parameters
		----------
		record : MarkedWord
			Record used by this operation.

		Returns
		-------
		tuple[int, int, str, list[str]] | None
			The current item for the spell overlay.
		"""
		if self.document is not self.editor.app.document or not self.enabled():
			return None
		if self.editor.get(record.first, record.last) != record.word:
			return None
		a = self.editor.source_offset(record.first)
		b = self.editor.source_offset(record.last)
		source = self.editor.app.document.text
		if source[a:b] != record.word:
			return None
		# An insertion at a word boundary may have extended the same word.
		for adjacent in (source[a-1:a] if a else '', source[b:b+1]):
			if adjacent and (adjacent.isalnum() or adjacent in "_'’"):
				return None
		prose = self.editor.app.document.index.prose_ranges
		position = bisect_right(prose, a, key=lambda span: span.start) - 1
		if position < 0 or b > prose[position].end:
			return None
		return a, b, record.word, record.suggestions

	def schedule_paint(self) -> None:
		"""Schedule the paint."""
		if not self.closed and self.paint_timer is None:
			self.paint_timer = self.editor.after(16, self.paint)

	def paint(self) -> None:
		"""Paint the spell overlay."""
		if self.closed: return
		self.paint_timer = None
		wanted = set()
		if self.records and self.editor.winfo_ismapped() and self.enabled():
			first = self.editor.index('@0,0')
			last = self.editor.index(f'@{self.editor.winfo_width()},{self.editor.winfo_height()}')
			# Ask Tk only for marks in the visible viewport rather than walking
			# every misspelling in a potentially very large document on each edit.
			visible = {self.mark_records[name].identity for kind, name, index in self.editor.dump(first, f'{last}+1c', mark=True) if name in self.mark_records}
			previous = self.editor.mark_previous(first)
			while previous and previous not in self.mark_records:
				previous = self.editor.mark_previous(previous)
			if previous and self.mark_records[previous].first == previous:
				visible.add(self.mark_records[previous].identity)
			for identity in visible:
				record = self.records[identity]
				if self.editor.compare(record.last, '<', first) or self.editor.compare(record.first, '>', last):
					continue
				if self.current_item(record) is None:
					continue
				start_box = self.editor.bbox(record.first)
				end_box = self.editor.bbox(f'{record.last}-1c')
				rows = {}
				if start_box and end_box and start_box[1] == end_box[1]:
					rows[start_box[1]+start_box[3]-2] = (start_box[0], end_box[0]+end_box[2])
				else:
					length = int(self.editor.tk.call('string', 'length', record.word))
					for offset in range(length):
						box = self.editor.bbox(f'{record.first}+{offset}c')
						if box:
							x, y, width, height = box
							left, right = rows.get(y+height-2, (x, x+width))
							rows[y+height-2] = min(left, x), max(right, x+width)
				for row, (y, (left, right)) in enumerate(sorted(rows.items())):
					left = max(0, left)
					right = min(right, self.editor.winfo_width()-2)
					if right <= left or y < 0 or y+3 > self.editor.winfo_height():
						continue
					key = record.identity, row
					wanted.add(key)
					canvas = self.drawings.get(key)
					if canvas is None:
						canvas = tk.Canvas(self.editor, height=3, highlightthickness=0, borderwidth=0, takefocus=False)
						canvas.line = canvas.create_line(0, 0, 2, 2, fill=palette(self.editor)['spelling'], width=1)
						canvas.signature = None
						canvas.bind('<Button-3>', lambda e, identity=record.identity: self.popup_record(e, identity))
						canvas.bind('<Button-1>', self.forward_click)
						install_wheel_routing(canvas)
						self.drawings[key] = canvas
					width = right-left
					signature = left, y, width, self.editor.cget('background')
					if canvas.signature != signature:
						if canvas.signature is None or canvas.signature[2] != width:
							points = [coordinate for x in range(0, width+2, 2) for coordinate in (x, 0 if x % 4 == 0 else 2)]
							canvas.coords(canvas.line, *points)
						canvas.configure(background=signature[3])
						# bbox coordinates already include Text padding and borders.
						canvas.place(x=left, y=y, width=width, height=3, bordermode="ignore")
						canvas.signature = signature
		for key in list(self.drawings):
			if key not in wanted:
				self.drawings.pop(key).destroy()

	def forward_click(self, event: tk.Event) -> str:
		"""Return the forward click for the spell overlay.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The forward click for the spell overlay.
		"""
		x = event.x_root-self.editor.winfo_rootx()
		y = event.y_root-self.editor.winfo_rooty()
		self.editor.focus_set()
		self.editor.event_generate('<Button-1>', x=x, y=y)
		self.editor.event_generate('<ButtonRelease-1>', x=x, y=y)
		return 'break'

	def popup_record(self, event: tk.Event, identity: int) -> str | None:
		"""Popup the record.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		identity : int
			Identity used by this operation.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		record = self.records.get(identity)
		if record is not None and (item := self.current_item(record)) is not None:
			return self.popup(event, item)
		return None

	def popup(self, event: types.SimpleNamespace, item: tuple[int, int, str, list[str]] | None=None) -> str:
		"""Popup the spell overlay.

		Parameters
		----------
		event : types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		item : tuple[int, int, str, list[str]] | None, optional
			Individual value or widget item being processed.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.editor.editor_menu.popup(event, item)

	def item_at(self, index: _tkinter.Tcl_Obj|str) -> tuple[int, int, str, list[str]] | None:
		"""Return the item at for the spell overlay.

		Parameters
		----------
		index : _tkinter.Tcl_Obj | str
			Index identifying the requested item or source position.

		Returns
		-------
		tuple[int, int, str, list[str]] | None
			The item at for the spell overlay.
		"""
		if not self.enabled():return None
		mark = self.editor.mark_previous(f'{index}+1c')
		while mark:
			record = self.mark_records.get(mark)
			if record is not None:
				if self.editor.compare(record.first, '<=', index) and self.editor.compare(index, '<', record.last):
					return self.current_item(record)
				return None
			mark = self.editor.mark_previous(mark)
		return None

	def correct(self, item: tuple[int, int, str, list[str]], value: str) -> None:
		"""Replace a misspelled source word with the selected suggestion.

		Parameters
		----------
		item : tuple[int, int, str, list[str]]
			Individual value or widget item being processed.
		value : str
			Value to validate, assign or convert.
		"""
		if self.closed: return
		a, b, word, _ = item
		if item not in self.mistakes:
			return
		if self.editor.app.draft is not None or self.editor.app.other_view_draft() is not None:
			self.root.status.set('Apply or cancel the component before editing surrounding text.')
			return
		self.editor.app.document.replace(a, b, value, a)
		self.editor.app.changed(a+len(value))
		self.editor.focus_set()

	def ignore(self, word: str) -> None:
		"""Ignore the spell overlay.

		Parameters
		----------
		word : str
			Word to inspect, check or add to the dictionary.
		"""
		if self.closed: return
		self.root.spell_service.ignore(self.language, word)
		self.root.refresh_spelling()

	def add(self, word: str) -> None:
		"""Add the spell overlay.

		Parameters
		----------
		word : str
			Word to inspect, check or add to the dictionary.
		"""
		if self.closed: return
		future = self.root.spell_service.add(self.language, word)
		def finish(completed) -> None:
			"""Finish the pending operation and update its completion state."""
			if self.closed:return
			self.add_timer = None
			try:
				future.result()
				self.root.refresh_spelling()
			except Exception as error:
				self.root.status.set(f'Cannot add word: {error}')
		watch_completion(self.editor,future,finish)

	def clear(self) -> None:
		"""Clear the spell overlay."""
		for canvas in self.drawings.values():
			canvas.destroy()
		self.drawings.clear()
		# A native parent may already have deleted the Text command. Always
		# release Python records, but only touch marks while that command lives.
		command = getattr(self.editor, '_raw', self.editor._w)
		if self.records and self.editor.tk.call('info', 'commands', command):
			for record in self.records.values():
				self.editor.tk.call(command, 'mark', 'unset', record.first, record.last)
		self.records.clear()
		self.mark_records.clear()

	def close(self) -> None:
		"""Close the spell overlay and release its resources."""
		if self.closed: return
		self.closed = True
		for name in ('timer', 'paint_timer', 'poll_timer', 'add_timer'):
			if getattr(self, name) is not None:
				self.editor.after_cancel(getattr(self, name))
				setattr(self, name, None)
		self.stop_request()
		self.clear()
		if self.menu:
			self.menu = None
