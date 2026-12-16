"""Internal archive-tree drag gestures without an OS drag-and-drop extension."""
from __future__ import annotations
from pathlib import PurePosixPath
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.panels.archive import ArchivePanel


class ArchiveDrag:
	"""Move files and folder subtrees between directories of one archive.

	Parameters
	----------
	panel : ArchivePanel
		Contents tree and project coordinator.
	"""
	def __init__(self, panel: ArchivePanel) -> None:
		"""Initialize the archive drag.

		Parameters
		----------
		panel : ArchivePanel
			Dockable panel to update or inspect.
		"""
		self.panel=panel;self.tree=panel.tree;self.origin='';self.target='';self.active=False
		self.start=(0,0);self.drag_y=0;self.scroll_timer: str | None=None;self.hover_timer: str | None=None
		self.tree.bind('<ButtonPress-1>',self.press,add=True)
		self.tree.bind('<B1-Motion>',self.motion,add=True)
		self.tree.bind('<ButtonRelease-1>',self.release,add=True)
		self.tree.bind('<Escape>',lambda event:self.cancel(),add=True)
		self.tree.bind('<<ThemeChanged>>',self.style_changed,add=True);self.style_changed()

	def style_changed(self, event: tk.Event | None=None) -> None:
		"""Use theme selection colors for the hovered destination.

		Parameters
		----------
		event : tkinter.Event, optional
			Theme notification from this tree.
		"""
		style=ttk.Style(self.tree)
		background=style.lookup('Treeview','background',('selected',)) or '#4a6984'
		foreground=style.lookup('Treeview','foreground',('selected',)) or '#ffffff'
		self.tree.tag_configure('archive_drop',background=background,foreground=foreground)

	def press(self, event: tk.Event) -> None:
		"""Capture a non-root source while retaining normal tree selection.

		Parameters
		----------
		event : tkinter.Event
			Mouse press in the tree.
		"""
		self.cancel();row=self.tree.identify_row(event.y)
		entry=self.panel.entries.get(row)
		if entry is None or not entry[1]:return
		if entry[1] in entry[0].folders and 'indicator' in self.tree.identify_element(event.x,event.y):return
		self.origin=row;self.start=(event.x,event.y)

	def motion(self, event: tk.Event | SimpleNamespace) -> str | None:
		"""Start after a small movement and highlight the destination folder.

		Parameters
		----------
		event : tkinter.Event or types.SimpleNamespace
			Current mouse coordinates.

		Returns
		-------
		str or None
			Propagation stop marker during an active drag.
		"""
		if not self.origin:return None
		if not self.active and abs(event.x-self.start[0])+abs(event.y-self.start[1])<6:return None
		self.active=True;self.drag_y=event.y
		self.tree.configure(cursor='fleur');self.highlight(self.tree.identify_row(event.y))
		self.update_scroll()
		return 'break'

	def highlight(self, row: str) -> None:
		"""Highlight a hovered row and expand closed folders after a pause.

		Parameters
		----------
		row : str
			Potential drop row.
		"""
		if row==self.target:return
		if self.target and self.tree.exists(self.target):self.tree.item(self.target,tags=())
		if self.hover_timer is not None:self.tree.after_cancel(self.hover_timer);self.hover_timer=None
		self.target=row
		if row and row in self.panel.entries:
			self.tree.item(row,tags=('archive_drop',))
			project,name=self.panel.entries[row]
			if not name or name in project.folders:self.hover_timer=self.tree.after(600,self.expand)

	def expand(self) -> None:
		"""Expand the current folder while dragging, without rebuilding the tree."""
		self.hover_timer=None
		if self.active and self.target and self.tree.exists(self.target):
			self.tree.item(self.target,open=True)
			self.update_scroll()

	def scroll_direction(self) -> int:
		"""Return the possible scroll direction at the last drag position."""
		if not self.active:return 0
		first,last=self.tree.yview()
		if self.drag_y<22 and first>0:return -1
		if self.drag_y>self.tree.winfo_height()-22 and last<1:return 1
		return 0

	def update_scroll(self) -> None:
		"""Start or stop autoscrolling in response to drag motion or expansion."""
		if self.scroll_direction():
			if self.scroll_timer is None:self.scroll_timer=self.tree.after(80,self.scroll)
		elif self.scroll_timer is not None:
			self.tree.after_cancel(self.scroll_timer);self.scroll_timer=None

	def scroll(self) -> None:
		"""Advance an actual edge scroll; stop once no movement is possible."""
		self.scroll_timer=None
		direction=self.scroll_direction()
		if not direction:return
		self.tree.yview_scroll(direction,'units')
		height=self.tree.winfo_height()
		self.highlight(self.tree.identify_row(max(0,min(height-1,self.drag_y))))
		self.update_scroll()

	def release(self, event: tk.Event) -> str | None:
		"""Drop into the folder under the pointer and finish the gesture.

		Parameters
		----------
		event : tkinter.Event
			Mouse release in the tree.

		Returns
		-------
		str or None
			Propagation stop marker when a drag was active.
		"""
		active=self.active;source=self.origin;target=self.tree.identify_row(event.y);self.cancel()
		if active:self.drop(source,target);return 'break'
		return None

	def drop(self, source: str, target: str) -> bool:
		"""Resolve tree rows to one archive-local move operation.

		Parameters
		----------
		source : str
			Source item row.
		target : str
			Destination folder or file row.

		Returns
		-------
		bool
			Whether the source was moved.
		"""
		origin=self.panel.entries.get(source);destination=self.panel.entries.get(target)
		if origin is None or destination is None or not origin[1]:return False
		project,name=origin
		if destination[0] is not project:
			self.panel.host.app.status.set('Drag archive items to a folder within the same project.');return False
		folder=destination[1]
		if folder in project.names:folder=str(PurePosixPath(folder).parent);folder='' if folder=='.' else folder
		if folder==name or folder.startswith(name+'/'):
			self.panel.host.app.status.set('A folder cannot be dropped inside itself.');return False
		new_name=str(PurePosixPath(folder)/PurePosixPath(name).name)
		if new_name==name:return False
		return self.panel.host.app.files.archives.members.move(project,name,new_name)

	def cancel(self) -> None:
		"""Release highlights and timers after dropping, canceling or destruction."""
		for timer in (self.scroll_timer,self.hover_timer):
			if timer is not None:self.tree.after_cancel(timer)
		self.scroll_timer=self.hover_timer=None
		if self.target and self.tree.exists(self.target):self.tree.item(self.target,tags=())
		self.tree.configure(cursor='');self.active=False;self.origin=self.target=''
