"""Document-aware reference and heading trees in independent docking panels."""
from __future__ import annotations
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
	from pathlib import Path
	from tyx.services.pdf import PdfBookmark
	from tyx.core.source_types import Target
	from tyx.ui.panels.docking import DockHost
	import tyx.ui.panels.docking
	import tyx.core.document


from tyx.ui.editor.tabulation import apply_tabs

from tyx.ui.icons import IconButton

from io import StringIO
from bisect import bisect_right
from collections import defaultdict
import re

import tkinter as tk
from tkinter import ttk

from tyx.ui.panels.docking import DockPanel
from tyx.core.navigation import reference_targets, outline_entries
from tyx.core.project import Location
from tyx.ui.themes.surfaces import register_surface


class BuildOutputPanel(DockPanel):
	"""Keep build logs and controls alive while moving or hiding the panel.

	Parameters
	----------
	host : DockHost
		Docking workspace that owns the panel and its application.
	"""

	def __init__(self, host: DockHost) -> None:
		"""Initialize the build output panel.

		Parameters
		----------
		host : DockHost
			Host used by this operation.
		"""
		super().__init__(host, 'build_output', 'Build output')
		self._output = StringIO()
		tools = ttk.Frame(self.content)
		tools.pack(fill='x')
		IconButton(tools,text='Stop build',command=host.app.builds.stop).pack(side='left')
		body = ttk.Frame(self.content)
		body.pack(fill='both',expand=True)
		body.rowconfigure(0,weight=1)
		body.columnconfigure(0,weight=1)
		self.text = tk.Text(body,wrap='none',font='TkFixedFont',height=6,width=1,state='disabled')
		register_surface(self.text,'field')
		apply_tabs(self.text)
		vertical = ttk.Scrollbar(body,command=self.text.yview)
		horizontal = ttk.Scrollbar(body,orient='horizontal',command=self.text.xview)
		self.text.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
		self.text.grid(row=0,column=0,sticky='nsew')
		vertical.grid(row=0,column=1,sticky='ns')
		horizontal.grid(row=1,column=0,sticky='ew')

	def revealed(self) -> None:
		self.host.app.update_build_output()

	@property
	def output(self) -> str:
		"""Return the output for the build output panel.

		Returns
		-------
		str
			The output for the build output panel.
		"""
		return self._output.getvalue()

	def append_output(self, chunk: str) -> None:
		"""Append a streamed log chunk without examining previous output.

		Parameters
		----------
		chunk : str
			Decoded output received since the previous update.
		"""
		if not chunk:return
		follow = self.text.yview()[1]>=.999
		self.text.configure(state='normal')
		self.text.insert('end',chunk)
		self._output.write(chunk)
		self.text.configure(state='disabled')
		if follow:self.text.see('end')

	def set_output(self,output: str) -> None:
		"""Set the output.

		Parameters
		----------
		output : str
			Output used by this operation.
		"""
		previous = self.output
		if output==previous:return
		if output.startswith(previous):
			self.append_output(output[len(previous):]);return
		follow = self.text.yview()[1]>=.999
		self.text.configure(state='normal')
		self.text.delete('1.0','end');self.text.insert('1.0',output)
		self._output = StringIO();self._output.write(output)
		self.text.configure(state='disabled')
		if follow:self.text.see('end')


class NavigationPanel(DockPanel):
	def __init__(self, host: tyx.ui.panels.docking.DockHost, name: str, title: str) -> None:
		"""Initialize the navigation panel.

		Parameters
		----------
		host : tyx.ui.panels.docking.DockHost
			Host used by this operation.
		name : str
			Name of the requested item, field or resource.
		title : str
			Title shown for the dialog, document or navigation item.
		"""
		super().__init__(host, name, title)
		self.locations, self.targets, self.keys = {}, {}, {}
		self.bookmarks: dict[str,PdfBookmark]={}
		self.bookmark_navigation: Callable[[PdfBookmark],None] | None=None
		self._bookmark_key=None
		self.tree = ttk.Treeview(self.content, columns=('kind',), selectmode='browse', show='tree headings')
		self.tree.heading('#0', text='Label / references' if name=='references' else 'Heading')
		self.tree.heading('kind', text='Kind')
		self.tree.column('#0', width=190)
		self.tree.column('kind', width=72, stretch=False)
		if name=='outline': self.tree.configure(displaycolumns=())
		bar = ttk.Scrollbar(self.content, command=self.tree.yview)
		self.tree.configure(yscrollcommand=bar.set)
		bar.pack(side='right',fill='y')
		self.tree.pack(fill='both',expand=True)
		self.tree.bind('<Double-1>', self.go)
		self.tree.bind('<Return>', self.go)
		self.tree.bind('<Button-1>', self.guard_navigation)
		self.tree.bind('<KeyPress>', self.guard_navigation)
		self.goto_button = IconButton(self.content,text='Go to selection',command=self.go)
		self.goto_button.pack(fill='x')
		self.label_button = None
		if name=='references':
			self.label_button = IconButton(self.content,text='Rename label…',command=lambda: host.app.label_selected(self))
			self.label_button.pack(fill='x')
		self.collapse_button = IconButton(self.content,text='Collapse all',command=self.collapse_all)
		self.collapse_button.pack(fill='x')
		self.diagnostics = ttk.Label(self.content,wraplength=245,foreground="#a04000",justify="left")
		self.bind("<Configure>",lambda e: self.diagnostics.configure(wraplength=max(80,self.content.winfo_width()-8)),add=True)

	def guard_navigation(self, event: tk.Event | None=None) -> str | None:
		"""Return the guard navigation for the navigation panel.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The guard navigation for the navigation panel.
		"""
		if self.bookmark_navigation is not None:return None
		return self.host.app.guard_reference_event(event)

	def populate_bookmarks(self, path: Path | None, bookmarks: tuple[PdfBookmark,...], navigate: Callable[[PdfBookmark],None], *, loading: bool=False, error: str='') -> None:
		"""Display PDF bookmark hierarchy without creating source locations.

		Parameters
		----------
		path : pathlib.Path or None
			Current PDF source path.
		bookmarks : tuple of PdfBookmark
			Worker-supplied bookmark entries in document order.
		navigate : callable
			Navigation handler for the currently active PDF pane.
		loading : bool, optional
			Whether page metadata is still loading.
		error : str, optional
			Initial metadata error, if no valid snapshot is available.
		"""
		self.bookmark_navigation=navigate
		key=(path,bookmarks,loading,error)
		if self._bookmark_key==key:return
		self._bookmark_key=key
		closed={key for row,key in self.keys.items() if not self.tree.item(row,'open')}
		selected={self.keys[row] for row in self.tree.selection() if row in self.keys};view=self.tree.yview()[0]
		self.tree.delete(*self.tree.get_children());self.locations.clear();self.targets.clear();self.keys.clear();self.bookmarks.clear()
		self.tree.heading('#0',text='Bookmark')
		identity=str(path);root='pdf';self.tree.insert('','end',iid=root,text=path.name if path else 'PDF',open=True)
		self.keys[root]=(identity,'file');parents=[]
		for number,bookmark in enumerate(bookmarks):
			while parents and parents[-1][0]>=bookmark.level:parents.pop()
			parent=parents[-1][1] if parents else root;row=f'pdf/bookmark{number}'
			self.tree.insert(parent,'end',iid=row,text=bookmark.title,open=True)
			self.keys[row]=(identity,'bookmark',number,bookmark.title);self.bookmarks[row]=bookmark;parents.append((bookmark.level,row))
		for row,entry_key in self.keys.items():
			self.tree.item(row,open=entry_key not in closed)
			if entry_key in selected:self.tree.selection_add(row)
		self.tree.yview_moveto(view)
		message=error or ('Loading bookmarks…' if loading else 'No bookmarks in this PDF.' if not bookmarks else '')
		self.diagnostics.configure(text=message)
		if message:self.diagnostics.pack(fill='x',pady=(3,0))
		else:self.diagnostics.pack_forget()

	def collapse_all(self) -> None:
		"""Close every branch, including nested headings and reference groups."""
		for row in self.keys: self.tree.item(row, open=False)

	def populate(self, documents: list[tyx.core.document.Document]) -> None:
		"""Populate the navigation panel.

		Parameters
		----------
		documents : list[tyx.core.document.Document]
			Documents used by this operation.
		"""
		self.bookmarks.clear();self.bookmark_navigation=None;self._bookmark_key=None
		if self.name=='outline':self.tree.heading('#0',text='Heading')
		self.diagnostics.pack_forget()
		closed = {key for row,key in self.keys.items() if not self.tree.item(row,'open')}
		selected = {self.keys[row] for row in self.tree.selection() if row in self.keys}
		view = self.tree.yview()[0]
		self.tree.delete(*self.tree.get_children())
		self.locations.clear(); self.targets.clear(); self.keys.clear()
		# Index once per refresh rather than scanning every reference per label.
		references = defaultdict(list)
		if self.name == 'references':
			for doc in documents:
				if not doc.index.references:continue
				starts = [0] + [match.end() for match in re.finditer('\n',doc.text)]
				previews = {}
				for ref in doc.index.references:
					line = bisect_right(starts,ref.start)
					if line not in previews:
						end = starts[line]-1 if line<len(starts) else len(doc.text)
						previews[line] = doc.text[starts[line-1]:end].strip()[:90]
					preview = previews[line]
					label = f'{doc.path.name if doc.path else "Untitled"}:{line}: {preview}'
					references[ref.name].append((doc,ref,label))
		for n, document in enumerate(documents):
			file = f'file{n}'
			identity = str(document.path) if document.path else 'Untitled'
			self.add('',file,document.path.name if document.path else 'Untitled',Location(document),('file',identity))
			if self.name=='outline':
				for i, entry in enumerate(outline_entries(document.index)):
					row = f'{file}/heading{i}'
					parent = file if entry.parent is None else f'{file}/heading{entry.parent}'
					self.add(parent,row,entry.title,Location(document,entry.target.span),(identity,'heading',i),entry.target)
			else:
				for i, target in enumerate(reference_targets(document.index)):
					row, name = f'{file}/target{i}', target.label.name
					refs = references[name]
					self.add(file,row,f'{name} ({len(refs)})',Location(document,target.span),(identity,'target',name,i),target,(target.kind,))
					for j,(doc,ref,label) in enumerate(refs):
						self.add(row,f'{row}/ref{j}',label,Location(doc,ref),(identity,'ref',name,str(doc.path),j),None,('reference',))
		for row,key in self.keys.items():
			self.tree.item(row,open=key not in closed)
			if key in selected: self.tree.selection_add(row)
		self.tree.yview_moveto(view)

	def add(self,parent: str,row: str,text: str,location: Location,key: tuple[str | int, ...],target: Target | None=None,values: tuple[str, ...]=()) -> None:
		"""Add the navigation panel.

		Parameters
		----------
		parent : str
			Parent widget or controller that owns the created resource.
		row : str
			Row index or item identifier used by the layout.
		text : str
			Text to inspect, display or transform.
		location : Location
			Location used by this operation.
		key : tuple[str | int, ...]
			Key identifying the requested item or cached result.
		target : Target | None, optional
			Destination or indexed target for the operation.
		values : tuple[str, ...], optional
			Values supplied for validation, lookup or assignment.
		"""
		self.tree.insert(parent,'end',iid=row,text=text,values=values,open=True)
		self.locations[row], self.keys[row] = location,key
		if target is not None: self.targets[row] = target

	def go(self,event: tk.Event | None=None) -> str:
		"""Return the go for the navigation panel.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The go for the navigation panel.
		"""
		app = self.host.app
		selection=self.tree.selection()
		if self.bookmark_navigation is not None:
			if selection and selection[0] in self.bookmarks:self.bookmark_navigation(self.bookmarks[selection[0]])
			return 'break'
		if app.guard_reference_event()=='break': return 'break'
		if app.draft is not None and not app.finish_draft(): return 'break'
		selection = self.tree.selection()
		if selection:
			location = self.locations.get(selection[0])
			if location: app.navigate_location(location)
		return 'break'
