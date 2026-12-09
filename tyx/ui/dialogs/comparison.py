"""Source-preserving comparison decoration and center-biased linked scrolling."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.text import WritingText


from bisect import bisect_left, bisect_right
from difflib import SequenceMatcher
import math
import tkinter as tk

from tyx.ui.editor.colors import palette
from tyx.ui.editor.scrolling import scroll_pixels


class LineComparison:
	"""Store diff intervals, rather than a second copy or per-line mapping.

	Parameters
	----------
	left : str
		Left-hand source text used by the comparison.
	right : str
		Right-hand source text used by the comparison.
	"""
	def __init__(self, left: str, right: str) -> None:
		"""Initialize the line comparison.

		Parameters
		----------
		left : str
			Left boundary or first compared value.
		right : str
			Right boundary or second compared value.
		"""
		self.opcodes = SequenceMatcher(None, left.splitlines(keepends=True), right.splitlines(keepends=True), autojunk=False).get_opcodes()
		self.starts = ([op[1] for op in self.opcodes], [op[3] for op in self.opcodes])
		self.gaps = ([], [])
		for kind, a, b, c, d in self.opcodes:
			if kind == 'equal': continue
			if d > c: self.gaps[0].append((b + 1, d - c, 'merge_disk_background'))
			if b > a: self.gaps[1].append((d + 1, b - a, 'merge_editor_background'))

	def anchor(self, side: int, top: float, bottom: float, center: float) -> tuple[float, float]:
		"""Prefer a visible common line nearest center; interpolate inside changes.

		Inputs/outputs use one-based Text line coordinates. Only intervals touching
		the visible region are examined, even for very large source files.

		Parameters
		----------
		side : int
			Compared pane index: zero for the left pane, one for the right.
		top : float
			First visible one-based text line in the active pane.
		bottom : float
			Last visible one-based text line in the active pane.
		center : float
			One-based text line at the active viewport center.

		Returns
		-------
		tuple of float
			Corresponding one-based line coordinates in the active and linked
			panes.
		"""
		start, stop = (1, 2) if side == 0 else (3, 4)
		first = max(0, bisect_right(self.starts[side], top - 1) - 1)
		best = None
		for index in range(first, len(self.opcodes)):
			op = self.opcodes[index]
			if op[start] + 1 > bottom: break
			if op[0] != 'equal': continue
			low, high = max(top, op[start] + 1), min(bottom, op[stop])
			if low > high: continue
			line = min(high, max(low, round(center)))
			other = line + op[3 if side == 0 else 1] - op[start]
			candidate = (abs(line - center), line, other)
			if best is None or candidate < best: best = candidate
		if best is not None: return float(best[1]), float(best[2])
		if not self.opcodes: return 1.0, 1.0
		op = self.opcodes[max(0, bisect_right(self.starts[side], center - 1) - 1)]
		a, b = op[start], op[stop]
		c, d = (op[3], op[4]) if side == 0 else (op[1], op[2])
		fraction = min(1, max(0, (center - 1 - a) / max(1, b - a)))
		return float(center), float(c + 1 + fraction * (d - c))


class LinkedComparison:
	"""Coalesce viewport changes and keep the other pane's common lines aligned.

	Parameters
	----------
	left : WritingText
		Left-hand comparison editor with linked scrolling.
	right : WritingText
		Right-hand comparison editor with linked scrolling.
	"""
	def __init__(self, left: WritingText, right: WritingText) -> None:
		"""Initialize the linked comparison.

		Parameters
		----------
		left : WritingText
			Left boundary or first compared value.
		right : WritingText
			Right boundary or second compared value.
		"""
		self.widgets = (left, right)
		self.model = LineComparison('', '')
		self.timer = None; self.leader = 0; self.closed = False; self.syncing = False
		self.views = [None, None]
		self.gap_lines = ([], [])
		for side, widget in enumerate(self.widgets):
			widget.configure(yscrollcommand=lambda first, last, s=side: self.scrolled(s, first, last))
			widget.bind('<Configure>', lambda event, s=side: self.schedule(s), add=True)
			widget.gap_gutter.bind('<Configure>', lambda event, s=side: self.schedule(s), add=True)

	def set_sources(self, left: str, right: str) -> None:
		"""Set the sources.

		Parameters
		----------
		left : str
			Left boundary or first compared value.
		right : str
			Right boundary or second compared value.
		"""
		self.model = LineComparison(left, right)
		self.gap_lines = tuple([gap[0] for gap in gaps] for gaps in self.model.gaps)
		for side, widget in enumerate(self.widgets):
			widget.tag_remove('difference', '1.0', 'end')
			role = 'merge_editor_background' if side == 0 else 'merge_disk_background'
			widget.comparison_color_role = role
			widget.tag_configure('difference', background=palette(widget)[role], underline=False)
			for op in self.model.opcodes:
				if op[0] == 'equal': continue
				a, b = (op[1], op[2]) if side == 0 else (op[3], op[4])
				if b > a: widget.tag_add('difference', f'{a+1}.0', f'{b+1}.0')
			widget.yview_moveto(0)
			self.views[side] = widget.yview()
		self.schedule(0)

	def scrolled(self, side: int, first: str, last: str) -> None:
		"""Keep the linked comparison panes aligned while scrolling.

		Parameters
		----------
		side : int
			Side used by this operation.
		first : str
			First value or interval in the operation.
		last : str
			Last value or interval in the operation.
		"""
		if self.closed: return
		widget = self.widgets[side]
		widget.vertical_scrollbar.set(first, last)
		view = widget.yview()
		if view != self.views[side]:
			self.views[side] = view
			if not self.syncing: self.schedule(side)

	def schedule(self, side: int) -> None:
		"""Schedule deferred linked comparison work without duplicating its timer.

		Parameters
		----------
		side : int
			Side used by this operation.
		"""
		if self.closed: return
		self.leader = side
		if self.timer is None: self.timer = self.widgets[0].after_idle(self.update)

	def update(self) -> None:
		"""Update the linked comparison."""
		self.timer = None
		if self.closed: return
		self.syncing = True
		try:
			side = self.leader; source = self.widgets[side]; peer = self.widgets[1-side]
			if source.winfo_ismapped() and peer.winfo_ismapped():
				height = source.winfo_height()
				top = int(source.index('@0,0').split('.')[0])
				bottom = int(source.index(f'@0,{height-1}').split('.')[0])
				center = int(source.index(f'@0,{height//2}').split('.')[0])
				line, other = self.model.anchor(side, top, bottom, center)
				position = source.dlineinfo(f'{int(line)}.0')
				if position:
					target_line = max(1, math.floor(other))
					index = f'{target_line}.0'
					if not peer.dlineinfo(index): peer.yview(index)
					peer_position = peer.dlineinfo(index)
					if peer_position:
						delta = peer_position[1] + (other-target_line)*peer_position[3] - position[1]
						if abs(delta) >= 1: scroll_pixels(peer, round(delta))
					self.views[1-side] = peer.yview()
			for i in (0, 1): self.paint_gaps(i)
		except tk.TclError:
			# A pending viewport notification can outlive the modal window.
			if not self.closed: raise
		finally: self.syncing = False

	def paint_gaps(self, side: int) -> None:
		"""Paint the gaps.

		Parameters
		----------
		side : int
			Side used by this operation.
		"""
		widget = self.widgets[side]; gutter = widget.gap_gutter
		colors = palette(widget)
		gutter.configure(background=colors['background'])
		gutter.delete('all')
		top = int(widget.index('@0,0').split('.')[0])
		bottom = int(widget.index(f'@0,{widget.winfo_height()}').split('.')[0]) + 1
		gaps = self.model.gaps[side]; starts = self.gap_lines[side]
		for line, count, role in gaps[bisect_left(starts, top):bisect_right(starts, bottom)]:
			position = widget.dlineinfo(f'{line}.0')
			if position is None:
				last = int(widget.index('end-1c').split('.')[0])
				position = widget.dlineinfo('end-1c') if line > last else None
				if position is None: continue
				y = position[1]+position[3]
			else: y = position[1]
			cy = min(gutter.winfo_height()-8, max(8, y))
			gutter.create_line(0, y, 44, y, fill=colors['foreground'], width=1)
			gutter.create_rectangle(1, cy-7, 38, cy+7, fill=colors[role], outline=colors['border'])
			gutter.create_text(19, cy, text=f'+{count}', fill=colors['foreground'], font='TkSmallCaptionFont')
			gutter.create_polygon(38, cy-4, 44, y, 38, cy+4, fill=colors[role], outline=colors['foreground'])

	def close(self) -> None:
		"""Close the linked comparison and release its resources."""
		self.closed = True
		if self.timer is not None:
			self.widgets[0].after_cancel(self.timer); self.timer = None
