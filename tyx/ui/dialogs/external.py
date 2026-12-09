"""Source comparison and explicit three-way conflict resolution."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.app
	import tyx.ui.controllers.external_files
	import tyx.ui.workspace.view


import tkinter as tk
from tkinter import ttk
from tyx.ui.dialogs.prompts import ModalDialog
from tyx.ui.icons import IconButton
from tyx.ui.editor.colors import text_options
from tyx.ui.editor.tabulation import apply_tabs
from tyx.core.merge import merge_parts, has_conflicts
from tyx.ui.dialogs.comparison import LinkedComparison
from tyx.ui.dialogs.merge_choices import MergeChoices


class ExternalReview(ModalDialog):
	shortcut_context="dialog"
	def __init__(self,app: tyx.ui.app.Application,tab: tyx.ui.workspace.view.DocumentTab,snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
		"""Initialize the external review.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		tab : tyx.ui.workspace.view.DocumentTab
			Document tab affected by the operation.
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot
			Captured immutable state to read, compare or restore.
		"""
		super().__init__(app,f'External changes — {snapshot.path.name}')
		self.app = app; self.tab = tab; self.document = tab.document; self.revision = tab.document.revision
		self.snapshot = snapshot; self.busy = False
		self.geometry('1000x720');self.minsize(700,500)
		ttk.Label(self.content,text='Compare the editor and disk versions. Applying a merge changes the editor only; Save writes it to disk.',wraplength=900,justify='left').pack(fill='x')
		self.book = ttk.Notebook(self.content); self.book.pack(fill='both',expand=True,pady=6)
		compare=ttk.PanedWindow(self.book,orient='horizontal');self.book.add(compare,text='Compare')
		self.mine = self.source_box(compare,'In editor',False); self.disk = self.source_box(compare,'On disk',False)
		self.comparison = LinkedComparison(self.mine,self.disk)
		ttk.Label(self.content,text='Colored lines belong to that version. Margin +N markers show where N lines from the other version are missing. Scrolling is linked around visible matching lines.',wraplength=900,justify='left').pack(fill='x')
		merge=ttk.Frame(self.book);self.book.add(merge,text='Merge')
		self.merged = self.source_box(merge,'Merged source · resolve any marked conflicts before applying',True)
		base=ttk.Frame(self.book);self.book.add(base,text='Last saved')
		self.base = self.source_box(base,'Common baseline',False)
		self.message = ttk.Label(self.content,wraplength=900,justify='left'); self.message.pack(fill='x')
		self.choices = MergeChoices(self); self.choices.pack(fill='x',before=self.message,pady=3)
		self.apply_button = IconButton(self.actions,text='Use Merged Text',icon_action='accept',command=self.accept); self.apply_button.pack(side='left',padx=3)
		self.refresh_button = IconButton(self.actions,text='Refresh Disk',icon_action='reset',command=self.refresh_disk); self.refresh_button.pack(side='left',padx=3)
		IconButton(self.actions,text='Cancel',command=self.cancel).pack(side='right',padx=3)
		self.bind('<Return>',lambda event:self.focus_get().invoke() if isinstance(self.focus_get(),ttk.Button) else None)
		self.present(tab.document.saved,tab.document.text,snapshot)
		self.initial_focus = self.apply_button

	def source_box(self,parent: ttk.Misc,title: str,editable: bool) -> tk.Text:
		"""Return the source box for the external review.

		Parameters
		----------
		parent : ttk.Misc
			Parent widget or controller that owns the created resource.
		title : str
			Title shown for the dialog, document or navigation item.
		editable : bool
			Whether to enable editable for this operation.

		Returns
		-------
		tk.Text
			The source box for the external review.
		"""
		frame=ttk.LabelFrame(parent,text=title,padding=2)
		if isinstance(parent,ttk.PanedWindow):parent.add(frame,weight=1)
		else:frame.pack(fill='both',expand=True)
		text=tk.Text(frame,wrap='none',width=35,height=15,undo=editable,font=self.tab.fonts['code'],**text_options(frame))
		vertical=ttk.Scrollbar(frame,command=text.yview);horizontal=ttk.Scrollbar(frame,orient='horizontal',command=text.xview)
		text.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
		frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
		column=1 if isinstance(parent,ttk.PanedWindow) else 0
		frame.columnconfigure(0,weight=0 if column else 1);frame.columnconfigure(column,weight=1)
		if column:
			text.gap_gutter=tk.Canvas(frame,width=44,highlightthickness=0,borderwidth=0)
			text.gap_gutter.grid(row=0,column=0,sticky='ns')
		text.vertical_scrollbar=vertical
		text.grid(row=0,column=column,sticky='nsew');vertical.grid(row=0,column=column+1,sticky='ns');horizontal.grid(row=1,column=column,sticky='ew')
		apply_tabs(text)
		text.configure(state='normal' if editable else 'disabled')
		return text

	def replace(self,widget: tk.Text,value: str,editable: bool=False) -> None:
		"""Replace the external review.

		Parameters
		----------
		widget : tk.Text
			Widget to configure, inspect or associate with the operation.
		value : str
			Value to validate, assign or convert.
		editable : bool, optional
			Whether to enable editable for this operation.
		"""
		widget.configure(state='normal');widget.delete('1.0','end');widget.insert('1.0',value)
		widget.edit_reset();widget.configure(state='normal' if editable else 'disabled')

	def present(self,base: str,mine: str,snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
		"""Populate the external-change dialog with its current comparison.

		Parameters
		----------
		base : str
			Base used by this operation.
		mine : str
			Mine used by this operation.
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot
			Captured immutable state to read, compare or restore.
		"""
		self.snapshot=snapshot
		parts=merge_parts(base,mine,snapshot.text);count=sum(part.conflicts for part in parts)
		for widget,value in ((self.base,base),(self.mine,mine),(self.disk,snapshot.text)):
			self.replace(widget,value)
		self.choices.present(parts)
		self.comparison.set_sources(mine,snapshot.text)
		self.message.configure(text=f'{count} overlapping change(s) marked in Merge. Resolve the markers before applying.' if count else 'Independent changes have been combined in Merge. Review the result before applying.')

	def set_busy(self,value: bool) -> None:
		"""Set the busy.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		self.busy=value
		self.choices.set_busy(value)
		for button in (self.apply_button,self.refresh_button):button.state(['disabled'] if value else ['!disabled'])

	def refresh_disk(self) -> None:
		"""Refresh the disk."""
		if self.busy:return
		self.set_busy(True)
		def ready(snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
			"""Refresh the comparison after the new disk snapshot is available.

			Parameters
			----------
			snapshot : tyx.ui.controllers.external_files.DiskSnapshot
				Captured immutable state to read, compare or restore.
			"""
			if not self.winfo_exists():return
			self.set_busy(False)
			if snapshot.path!=self.snapshot.path:
				self.message.configure(text='The document path changed. Copy the merged text and reopen the review.');return
			if snapshot.error or snapshot.missing:
				self.message.configure(text=snapshot.error or 'Disk file is missing. Your merged text remains here.');return
			# Rebase the current merge onto the newer disk version, preserving manual edits.
			self.present(self.snapshot.text,self.merged.get('1.0','end-1c'),snapshot)
		self.app.external_files.read(self.tab,ready)

	def destroy(self) -> None:
		"""Destroy the external review and release its resources."""
		if hasattr(self,'choices'):self.choices.close()
		if hasattr(self,'comparison'):self.comparison.close()
		super().destroy()

	def accept(self) -> None:
		"""Confirm the current external review selection."""
		if self.busy:return
		value=self.merged.get('1.0','end-1c')
		if has_conflicts(value):
			self.book.select(1);self.message.configure(text='Resolve the conflict markers in Merge before applying.');return
		self.set_busy(True)
		def ready(snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
			"""Apply the selected review outcome after the disk check finishes.

			Parameters
			----------
			snapshot : tyx.ui.controllers.external_files.DiskSnapshot
				Captured immutable state to read, compare or restore.
			"""
			if not self.winfo_exists():return
			self.set_busy(False)
			if snapshot.error or snapshot.missing or snapshot.data!=self.snapshot.data or snapshot.path!=self.snapshot.path:
				self.message.configure(text='Disk changed again or is unavailable. Your merged text is retained. Use Refresh Disk before applying.');return
			if self.tab.document is not self.document or self.document.revision!=self.revision or any(view.draft is not None for view in self.tab.views):
				self.message.configure(text='The editor changed while this review was open. Copy the merged text and reopen the review.');return
			# The editable merge can change while the background disk check runs.
			current=self.merged.get('1.0','end-1c')
			if has_conflicts(current):
				self.book.select(1);self.message.configure(text='Resolve the conflict markers in Merge before applying.');return
			self.app.apply_disk_version(self.tab,snapshot,current)
			self.finish()
		self.app.external_files.read(self.tab,ready)
