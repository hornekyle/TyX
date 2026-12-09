"""Read-only inspection of the application's categorized configuration files."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.settings.preferences import Preferences


class ConfigurationFiles:
	def __init__(self, parent: ttk.Frame, preferences: Preferences) -> None:
		"""Initialize the configuration files.

		Parameters
		----------
		parent : ttk.Frame
			Parent widget or controller that owns the created resource.
		preferences : Preferences
			Persistent application preferences used by the owner.
		"""
		self.preferences=preferences
		parent.columnconfigure(0,weight=0);parent.columnconfigure(1,weight=0);parent.columnconfigure(2,weight=1)
		parent.rowconfigure(1,weight=1);parent.rowconfigure(3,weight=3)
		listing=ttk.Frame(parent);listing.grid(row=1,column=0,columnspan=3,sticky='nsew',pady=(10,6))
		listing.rowconfigure(0,weight=1);listing.columnconfigure(0,weight=1)
		self.tree=ttk.Treeview(listing,columns=('category','location','status'),show='headings',selectmode='browse',height=8)
		for name,title,width in (('category','Category',155),('location','File location',570),('status','Status',100)):
			self.tree.heading(name,text=title);self.tree.column(name,width=width,minwidth=80,stretch=name=='location')
		self.tree.grid(row=0,column=0,sticky='nsew')
		vertical=ttk.Scrollbar(listing,command=self.tree.yview);vertical.grid(row=0,column=1,sticky='ns')
		horizontal=ttk.Scrollbar(listing,orient='horizontal',command=self.tree.xview);horizontal.grid(row=1,column=0,sticky='ew')
		self.tree.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
		self.location=ttk.Label(parent,text='Select a configuration file to view its saved contents (read only).',wraplength=850,justify='left')
		self.location.grid(row=2,column=0,columnspan=3,sticky='ew',pady=(0,4))
		viewer=ttk.Frame(parent);viewer.grid(row=3,column=0,columnspan=3,sticky='nsew')
		viewer.rowconfigure(0,weight=1);viewer.columnconfigure(0,weight=1)
		self.text=tk.Text(viewer,state='disabled',wrap='none',font='TkFixedFont',width=70,height=14)
		self.text.grid(row=0,column=0,sticky='nsew')
		vertical=ttk.Scrollbar(viewer,command=self.text.yview);vertical.grid(row=0,column=1,sticky='ns')
		horizontal=ttk.Scrollbar(viewer,orient='horizontal',command=self.text.xview);horizontal.grid(row=1,column=0,sticky='ew')
		self.text.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
		self.tree.bind('<<TreeviewSelect>>',self.show)
		self.items={}

	def refresh(self) -> None:
		"""Refresh the configuration files from its current state."""
		selected=self.tree.selection()
		self.items={item.category:item for item in self.preferences.configuration_files()}
		for name,item in self.items.items():
			values=(name,str(item.path.absolute()),'Saved' if item.path.is_file() else 'Not created')
			if self.tree.exists(name):self.tree.item(name,values=values)
			else:self.tree.insert('','end',iid=name,values=values)
		self.tree.selection_set(selected[0] if selected and selected[0] in self.items else next(iter(self.items)))
		self.show()

	def show(self, event: tk.Event | None=None) -> None:
		"""Show the configuration files.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		selection=self.tree.selection()
		if not selection or selection[0] not in self.items:return
		item=self.items[selection[0]]
		self.location.configure(text=str(item.path.absolute())+' (read only; saved contents)')
		try:
			with item.path.open('rb') as stream:raw=stream.read(4*1024*1024+1)
			content=raw[:4*1024*1024].decode('utf-8-sig',errors='replace')
			if len(raw)>4*1024*1024:content+='\n[Preview truncated at 4 MiB.]'
		except FileNotFoundError:
			content='This configuration file has not been created. Settings are using defaults or values from the previous combined preferences file. Files are split on the next settings save.'
		except OSError as error:content=f'Could not read this file: {error}'
		self.text.configure(state='normal');self.text.delete('1.0','end');self.text.insert('1.0',content);self.text.configure(state='disabled')
