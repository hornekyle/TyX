"""One-click per-region merge choices, anchored to an editable result buffer."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.dialogs.external
	import tyx.ui.controllers.external_files


import tkinter as tk
from tkinter import ttk
from tyx.ui.icons import IconButton
from tyx.core.merge import has_conflicts


class MergeChoices(ttk.LabelFrame):
	def __init__(self, review: tyx.ui.dialogs.external.ExternalReview) -> None:
		"""Initialize the merge choices.

		Parameters
		----------
		review : tyx.ui.dialogs.external.ExternalReview
			Review used by this operation.
		"""
		super().__init__(review.content, text='Changes: select a row, then keep the editor or disk version', padding=2)
		self.review = review; self.text = review.merged; self.regions = {}; self.timer = None; self.closed = False
		self.tree = ttk.Treeview(self,columns=('change','lines','result'),show='headings',height=4,selectmode='browse')
		for key,label,width in (('change','Change',90),('lines','Editor / disk lines',190),('result','Current result',160)):
			self.tree.heading(key,text=label);self.tree.column(key,width=width,minwidth=70,stretch=key in ('lines','result'))
		self.tree.grid(row=0,column=0,sticky='nsew')
		scroll=ttk.Scrollbar(self,command=self.tree.yview);scroll.grid(row=0,column=1,sticky='ns');self.tree.configure(yscrollcommand=scroll.set)
		self.columnconfigure(0,weight=1);self.rowconfigure(0,weight=1)
		bar=ttk.Frame(self);bar.grid(row=1,column=0,columnspan=2,sticky='ew')
		self.editor_button = IconButton(bar,text='Keep editor',icon_action='accept',command=lambda:self.choose_selected('editor')); self.editor_button.pack(side='left')
		self.disk_button = IconButton(bar,text='Keep disk',icon_action='accept',command=lambda:self.choose_selected('disk')); self.disk_button.pack(side='left',padx=3)
		ttk.Label(bar,text='Updates Merge only; apply when ready.',wraplength=330).pack(side='left',padx=5)
		self.tree.bind('<<TreeviewSelect>>',self.reveal)
		self.text.bind('<<Modified>>',self.modified,add=True)

	def present(self, parts: list[tyx.ui.controllers.external_files.MergePart]) -> None:
		"""Display the merge regions and their selected source versions.

		Parameters
		----------
		parts : list[tyx.ui.controllers.external_files.MergePart]
			Ordered fragments that make up the source or result.
		"""
		if self.timer is not None:self.after_cancel(self.timer);self.timer=None
		for row in self.regions:
			self.text.mark_unset('merge_first_'+row,'merge_last_'+row)
		self.regions.clear();self.tree.delete(*self.tree.get_children())
		self.text.delete('1.0','end');editor_line=disk_line=1
		for part in parts:
			first=self.text.index('end-1c');self.text.insert('end-1c',part.result);last=self.text.index('end-1c')
			if part.editor!=part.disk:
				row=str(len(self.regions)+1)
				self.text.mark_set('merge_first_'+row,first);self.text.mark_gravity('merge_first_'+row,'left')
				self.text.mark_set('merge_last_'+row,last);self.text.mark_gravity('merge_last_'+row,'left')
				self.regions[row]=(part,editor_line,disk_line)
				def lines(start: int,value: str) -> str:
					"""Return the lines for the present.

					Parameters
					----------
					start : int
						Inclusive start of the affected range.
					value : str
						Value to validate, assign or convert.

					Returns
					-------
					str
						The lines for the present.
					"""
					count=len(value.splitlines())
					return f'{start}-{start+count-1}' if count>1 else str(start) if count else f'at {start} (empty)'
				self.tree.insert('', 'end',iid=row,values=(row,lines(editor_line,part.editor)+' / '+lines(disk_line,part.disk),''))
			editor_line+=part.editor.count('\n');disk_line+=part.disk.count('\n')
		for row in self.regions:self.text.mark_gravity('merge_last_'+row,'right')
		self.tree.configure(height=min(4,max(1,len(self.regions))))
		if self.regions:self.pack(fill='x',before=self.review.message,pady=3)
		else:self.pack_forget()
		self.text.edit_reset();self.text.edit_modified(False);self.update_status()

	def bounds(self, row: str) -> tuple[str, str]:
		"""Return the bounds for the merge choices.

		Parameters
		----------
		row : str
			Row index or item identifier used by the layout.

		Returns
		-------
		tuple[str, str]
			The bounds for the merge choices.
		"""
		return self.text.index('merge_first_'+row),self.text.index('merge_last_'+row)

	def choose_selected(self,side: str) -> None:
		"""Choose the selected.

		Parameters
		----------
		side : str
			Side used by this operation.
		"""
		selection=self.tree.selection()
		if selection:self.choose(selection[0],side)

	def choose(self,row: str,side: str) -> None:
		"""Choose the merge choices.

		Parameters
		----------
		row : str
			Row index or item identifier used by the layout.
		side : str
			Side used by this operation.
		"""
		if self.closed or self.review.busy or row not in self.regions:return
		if side not in ('editor','disk'):raise ValueError('Choose editor or disk.')
		first,last=self.bounds(row)
		# A manual deletion may collapse neighboring regions onto one boundary.
		# Remember their order so inserting a choice cannot capture those regions.
		coincident=[]
		for other in self.regions:
			if other==row:continue
			start,end=self.bounds(other)
			if self.text.compare(start,'<',last) and self.text.compare(end,'>',first):
				self.review.message.configure(text='Manual edits now span multiple changes. Edit this section directly in Merge to preserve those edits.');return
			for name,index in (('merge_first_'+other,start),('merge_last_'+other,end)):
				if index in (first,last):coincident.append((name,int(other)<int(row)))
		part=self.regions[row][0];value=getattr(part,side)
		self.text.edit_separator();self.text.replace(first,last,value);self.text.edit_separator()
		new_last=self.text.index('merge_last_'+row)
		for name,before in coincident:self.text.mark_set(name,first if before else new_last)
		self.update_status()
		self.review.message.configure(text=f'Change {row}: kept the {side} version in Merge. The document and disk file have not been changed.')

	def reveal(self,event: tk.Event | None=None) -> None:
		"""Reveal the merge choices.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		selection=self.tree.selection()
		if not selection or selection[0] not in self.regions:return
		_,editor,disk=self.regions[selection[0]]
		self.review.mine.see(f'{editor}.0');self.review.disk.see(f'{disk}.0')
		self.review.comparison.schedule(0)

	def modified(self,event: tk.Event | None=None) -> None:
		"""Handle edits to the current source field.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closed or not self.text.edit_modified():return
		self.text.edit_modified(False)
		if self.timer is not None:self.after_cancel(self.timer)
		self.timer=self.after(120,self.update_status)

	def update_status(self) -> None:
		"""Update the status."""
		if self.closed:return
		if self.timer is not None:self.after_cancel(self.timer);self.timer=None
		for row,(part,_,_) in self.regions.items():
			value=self.text.get(*self.bounds(row))
			status='Unresolved' if has_conflicts(value) else 'Editor' if value==part.editor else 'Disk' if value==part.disk else 'Automatic mix' if value==part.result else 'Manual edit'
			if self.tree.set(row,'result')!=status:self.tree.set(row,'result',status)

	def set_busy(self,value: bool) -> None:
		"""Set the busy.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		for button in (self.editor_button,self.disk_button):button.state(['disabled'] if value else ['!disabled'])

	def close(self) -> None:
		"""Close the merge choices and release its resources."""
		self.closed=True
		if self.timer is not None:self.after_cancel(self.timer);self.timer=None
