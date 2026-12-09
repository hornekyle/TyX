"""Dockable find/replace panel with individually selectable source matches."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.panels.docking
	import tyx.ui.workspace.view


from tyx.ui.icons import IconButton

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageTk

from tyx.ui.panels.docking import DockPanel
from tyx.core.search import find_matches, replacement_edits


class FindPanel(DockPanel):
	shortcut_context = "find"
	def __init__(self,host: tyx.ui.panels.docking.DockHost) -> None:
		"""Initialize the find panel.

		Parameters
		----------
		host : tyx.ui.panels.docking.DockHost
			Host used by this operation.
		"""
		super().__init__(host,'find_replace','Find and replace')
		self.app = host.app
		self.floating_geometry = '850x420'
		self.field_widgets = []; self.flow_widgets = []; self.flow_rows = []; self.flow_signature = None
		self.query = tk.StringVar(self); self.replacement = tk.StringVar(self)
		self.find_escapes = tk.BooleanVar(self,value=False); self.replace_escapes = tk.BooleanVar(self,value=False)
		self.case = tk.BooleanVar(self,value=False); self.words = tk.BooleanVar(self,value=False)
		self.regex = tk.BooleanVar(self,value=False); self.selected_only = tk.BooleanVar(self,value=False)
		self.message = tk.StringVar(self,value='Find in the active document. All matches start checked.')
		self.target = None; self.selection_target = None; self.selection_scope = None; self.selection_snapshot = None
		self.result_document = None; self.insert_timer = None
		self.matches = []; self.snapshot = None; self.signature = None; self.generation = 0
		self.icons = {}
		for selected in (False,True):
			image=Image.new('RGBA',(16,16),(0,0,0,0));draw=ImageDraw.Draw(image)
			draw.rectangle((1,1,14,14),fill='white',outline='#666666')
			if selected: draw.line((3,7,6,11,12,4),fill='#008000',width=2)
			self.icons[selected]=ImageTk.PhotoImage(image,master=self)
		fields=ttk.Frame(self.content);fields.pack(fill='x');fields.columnconfigure(1,weight=1)
		for row,label,variable,toggle in ((0,'Find:',self.query,self.find_escapes),(1,'Replace:',self.replacement,self.replace_escapes)):
			label_widget=ttk.Label(fields,text=label);label_widget.grid(row=row,column=0,sticky='w',padx=(0,4))
			entry=ttk.Entry(fields,textvariable=variable);entry.grid(row=row,column=1,sticky='ew',pady=1)
			check=ttk.Checkbutton(fields,text=r'C escapes (\n, \t, ...)',variable=toggle);check.grid(row=row,column=2,sticky='w',padx=4)
			self.field_widgets.append((label_widget,entry,check))
			entry.bind('<Return>',lambda e:self.find_all())
			entry.bind('<Escape>',lambda e:self.hide())
			entry.bind('<Control-f>',lambda e:self.focus_find())
			entry.bind('<Control-h>',lambda e:self.focus_find())
			if row==0:self.find_entry = entry
		options=ttk.Frame(self.content);options.pack(fill='x')
		option_widgets=[]
		for label,variable in (('Match case',self.case),('Whole words',self.words),('Regular expression',self.regex),('Selected text only',self.selected_only)):
			widget=ttk.Checkbutton(options,text=label,variable=variable);option_widgets.append(widget)
		buttons=ttk.Frame(self.content);buttons.pack(fill='x')
		button_widgets=[]
		for label,command in (('Find all',self.find_all),('Previous',lambda:self.step(-1)),('Next',lambda:self.step(1)),('Replace current',self.replace_one),('Replace all checked',self.replace_all),('Check all',lambda:self.check_all(True)),('Uncheck all',lambda:self.check_all(False)),('Close',self.hide)):
			widget=IconButton(buttons,text=label,command=command,width=0);button_widgets.append(widget)
		self.flow_widgets=[option_widgets,button_widgets]
		self.flow_rows=[[],[]]
		area=ttk.Frame(self.content);area.pack(fill='both',expand=True)
		self.tree = ttk.Treeview(area,columns=('line','column','context'),show='tree headings',selectmode='browse',height=5)
		for name,label,width in (('#0','Use',38),('line','Line',55),('column','Column',60),('context','Match / source context',430)):
			self.tree.heading(name,text=label);self.tree.column(name,width=width,stretch=name=='context')
		bar=ttk.Scrollbar(area,command=self.tree.yview);self.tree.configure(yscrollcommand=bar.set)
		bar.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
		self.tree.bind('<Button-1>',self.click);self.tree.bind('<space>',self.toggle_selected)
		self.tree.bind('<Double-1>',self.go);self.tree.bind('<Return>',self.go)
		self.status_label = ttk.Label(self.content,textvariable=self.message,anchor='w',width=1,wraplength=600)
		self.status_label.pack(fill='x')
		self.content.bind('<Configure>',self.layout_controls,add=True)
		self.tree.bind('<Escape>',lambda e:self.hide())
		self.bind('<Escape>',lambda e:self.hide())

	def layout_controls(self,event: tk.Event | None=None) -> None:
		"""Layout the controls.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		width=max(120,self.content.winfo_width()-6)
		signature=(width,tuple(widget.winfo_reqwidth() for widgets in self.flow_widgets for widget in widgets))
		if signature==self.flow_signature:return
		self.flow_signature=signature
		for group,widgets in enumerate(self.flow_widgets):
			rows=self.flow_rows[group]
			for widget in widgets: widget.pack_forget()
			for frame in rows: frame.pack_forget()
			row=used=0
			for widget in widgets:
				requested=widget.winfo_reqwidth()+4
				if used and used+requested>width: row+=1;used=0
				if row>=len(rows):rows.append(ttk.Frame(widget.master))
				rows[row].pack(fill='x')
				widget.pack(in_=rows[row],side='left',padx=1,pady=1)
				widget.lift()
				used+=requested
		for i,(label,entry,toggle) in enumerate(self.field_widgets):
			row=i*2 if width<550 else i
			label.grid_configure(row=row,column=0)
			entry.grid_configure(row=row,column=1)
			toggle.grid_configure(row=row+1 if width<550 else row,column=1 if width<550 else 2)
		self.status_label.configure(wraplength=width)

	def focus_find(self) -> str:
		"""Focus the find.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.find_entry.focus_set()
		return 'break'

	def open(self) -> None:
		"""Open the find panel."""
		self.target=self.app.active_view
		self.selection_target=self.app.active_session()
		self.selection_scope=self.selection_target.editor.selection()
		self.selection_snapshot=self.selection_target.document.text
		self.app.show_panel('find_replace')
		self.find_entry.focus_set();self.find_entry.selection_range(0,'end')

	def hide(self) -> str:
		"""Hide the find panel.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.dock('hidden')
		self.app.editor.focus_set()
		return 'break'

	def options(self) -> tuple[str, bool, bool, bool, bool, bool]:
		"""Return the options for the find panel.

		Returns
		-------
		tuple[str, bool, bool, bool, bool, bool]
			The options for the find panel.
		"""
		return (self.query.get(),self.case.get(),self.words.get(),self.regex.get(),self.find_escapes.get(),self.selected_only.get())

	def valid_target(self) -> tyx.ui.workspace.view.DocumentTab | None:
		"""Return the valid target for the find panel.

		Returns
		-------
		tyx.ui.workspace.view.DocumentTab | None
			The valid target for the find panel.
		"""
		if self.target is None or not any(self.target is session for session in self.app.sessions()):
			self.target=self.app.active_view
			self.selection_scope=None
		return self.target

	def find_all(self) -> str:
		"""Find the all.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.target=self.selection_target if self.selected_only.get() else self.app.active_view
		target=self.valid_target()
		if not target.finish_draft():return 'break'
		try:
			scope=None
			if self.selected_only.get():
				if self.selection_scope is None or self.selection_snapshot!=target.document.text:
					raise ValueError('Select source text and reopen Find and replace to set the search range.')
				scope=self.selection_scope
			self.matches=find_matches(target.document.text,self.query.get(),case_sensitive=self.case.get(),whole_word=self.words.get(),regex=self.regex.get(),escapes=self.find_escapes.get(),scope=scope)
			self.snapshot=target.document.text;self.signature=self.options();self.result_document=target.document
		except ValueError as error:
			self.message.set(str(error));return 'break'
		self.generation+=1;generation=self.generation
		if self.insert_timer is not None:self.after_cancel(self.insert_timer);self.insert_timer=None
		self.tree.delete(*self.tree.get_children())
		def insert(start: int=0) -> None:
			"""Insert the find all.

			Parameters
			----------
			start : int, optional
				Inclusive start of the affected range.
			"""
			self.insert_timer=None
			if generation!=self.generation or not self.winfo_exists():return
			for i in range(start,min(start+200,len(self.matches))):
				item=self.matches[i]
				self.tree.insert('','end',iid=str(i),image=self.icons[item.checked],values=(item.line,item.column,item.context))
			if start+200<len(self.matches):self.insert_timer=self.after(1,lambda:insert(start+200))
		insert();self.update_message()
		return 'break'

	def update_message(self) -> None:
		"""Update the message."""
		self.message.set(f'{len(self.matches)} matches; {sum(item.checked for item in self.matches)} checked for Replace all.')

	def click(self,event: tk.Event) -> str | None:
		"""Return the click for the find panel.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The click for the find panel.
		"""
		row=self.tree.identify_row(event.y)
		if row and self.tree.identify_column(event.x)=='#0':
			self.tree.selection_set(row);self.toggle_selected();return 'break'
		return None

	def toggle_selected(self,event: tk.Event | None=None) -> str:
		"""Toggle the selected.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		for row in self.tree.selection():
			item=self.matches[int(row)];item.checked=not item.checked
			self.tree.item(row,image=self.icons[item.checked])
		self.update_message();return 'break'

	def check_all(self,value: bool) -> None:
		"""Check the all.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		for i,item in enumerate(self.matches):
			item.checked=value
			if self.tree.exists(str(i)):self.tree.item(str(i),image=self.icons[value])
		self.update_message()

	def fresh(self) -> bool:
		"""Return the fresh for the find panel.

		Returns
		-------
		bool
			The fresh for the find panel.
		"""
		if self.valid_target().document is not self.result_document or self.target.document.text!=self.snapshot or self.options()!=self.signature:
			self.message.set('Search text, options, or source changed. Use Find all again before replacing.')
			return False
		return True

	def go(self,event: tk.Event | None=None) -> str:
		"""Return the go for the find panel.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The go for the find panel.
		"""
		if not self.fresh():return 'break'
		if not self.app.references_available():
			self.message.set('Wait for the editor to finish loading before navigating.');return 'break'
		rows=self.tree.selection()
		if rows:
			item=self.matches[int(rows[0])]
			self.target.navigate_source(item.start,item.end)
		return 'break'

	def step(self,direction: int) -> None:
		"""Step the find panel.

		Parameters
		----------
		direction : int
			Direction of traversal, movement or replay.
		"""
		if not self.matches or not self.fresh():return
		rows=self.tree.selection();index=(int(rows[0])+direction)%len(self.matches) if rows else (0 if direction>0 else len(self.matches)-1)
		if self.tree.exists(str(index)):
			self.tree.selection_set(str(index));self.tree.see(str(index));self.go()

	def replace_one(self) -> None:
		"""Replace the one."""
		rows=self.tree.selection()
		if rows:self.replace_indices({int(rows[0])})

	def replace_all(self) -> None:
		"""Replace the all."""
		self.replace_indices({i for i,item in enumerate(self.matches) if item.checked})

	def replace_indices(self,indices: set[int]) -> None:
		"""Replace the indices.

		Parameters
		----------
		indices : set[int]
			Indices used by this operation.
		"""
		if not self.fresh():return
		if self.target.draft is not None or self.target.other_view_draft() is not None:
			if not self.target.finish_draft() or not self.fresh():return
		try:
			chosen=[item for i,item in enumerate(self.matches) if i in indices]
			# Replace selected row regardless of its Replace-all checkbox.
			from dataclasses import replace
			edits=replacement_edits([replace(item,checked=True) for item in chosen],self.replacement.get(),escapes=self.replace_escapes.get(),regex=self.regex.get())
			if not edits:self.message.set('No matches checked for replacement.');return
			cursor=self.target.editor.source_offset('insert')
			self.target.document.replace_many(edits,cursor)
			if self.selection_scope:
				a,b=self.selection_scope;self.selection_scope=(a,b+sum(len(value)-(end-start) for start,end,value in edits))
			self.selection_snapshot=self.target.document.text
			self.target.changed(min(start for start,_,_ in edits))
			self.find_all();self.message.set(f'Replaced {len(edits)} occurrences. {len(self.matches)} matches remain.')
		except ValueError as error:self.message.set(str(error))

	def destroy(self) -> None:
		"""Destroy the find panel and release its resources."""
		self.generation+=1
		if self.insert_timer is not None:self.after_cancel(self.insert_timer);self.insert_timer=None
		super().destroy()
		self.icons.clear()
		for name in ('query','replacement','find_escapes','replace_escapes','case','words','regex','selected_only','message','target','selection_target','app'):setattr(self,name,None)
