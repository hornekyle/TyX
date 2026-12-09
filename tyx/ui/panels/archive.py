"""Dockable directory browser and membership actions for archive projects."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from tyx.ui.panels.docking import DockPanel
from tyx.ui.menus import Menu
from tyx.ui.panels.archive_drag import ArchiveDrag
from tyx.ui.file_icons import file_icons, file_icon_key
from tyx.ui.icons import IconButton
from tyx.ui.menu_icons import menu_icon

if TYPE_CHECKING:
	from tyx.ui.panels.docking import DockHost
	from tyx.services.typz import ArchiveProject


class ArchivePanel(DockPanel):
	"""Explore and reorganize projects without reopening their ZIP files.

	Parameters
	----------
	host : DockHost
		Docking and application owner.
	"""
	def __init__(self, host: DockHost) -> None:
		"""Initialize the archive panel.

		Parameters
		----------
		host : DockHost
			Host used by this operation.
		"""
		super().__init__(host,'archive','Archive contents')
		self.entries: dict[str,tuple[ArchiveProject,str]]={}
		self.icons=file_icons(self)
		self.buttons={}
		self.project_tools=ttk.Frame(self.content);self.project_tools.pack(fill='x')
		project_actions=(('New project…',host.app.files.archives.new_project),('Save project',self.save_selected),('Open project…',host.app.files.archives.open_project),('Close project',self.close_selected))
		member_actions=(('Add files…',lambda:self.member_action('add_file')),('New file…',lambda:self.member_action('new_file')),('New folder…',lambda:self.member_action('new_folder')),('Delete',self.delete_selected))
		self.add_buttons(self.project_tools,project_actions)
		body=ttk.Frame(self.content);body.pack(fill='both',expand=True)
		self.tree=ttk.Treeview(body,show='tree',selectmode='browse',height=8)
		bar=ttk.Scrollbar(body,command=self.tree.yview);self.tree.configure(yscrollcommand=bar.set)
		bar.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
		self.tree.bind('<Double-1>',lambda event:self.open_selected());self.tree.bind('<Return>',lambda event:self.open_selected())
		self.tree.bind('<<TreeviewSelect>>',self.update_actions)
		self.tree.bind('<Delete>',lambda event:self.delete_selected());self.tree.bind('<F2>',lambda event:self.rename_selected())
		self.tree.bind('<Button-3>',self.popup)
		self.context_menu=Menu(self,tearoff=False)
		for label,command in (*project_actions,('Save project as…',self.save_as_selected)):
			self.context_menu.add_command(label=label,command=command)
		self.context_menu.add_separator()
		for label,command in (*member_actions,('Rename…',self.rename_selected)):
			self.context_menu.add_command(label=label,command=command)
		self.member_tools=ttk.Frame(self.content);self.member_tools.pack(fill='x')
		self.message=ttk.Label(self.member_tools,text='',wraplength=235)
		self.message.grid(row=0,column=0,columnspan=2,sticky='ew')
		self.message.bind('<Configure>',self.wrap_description)
		self.add_buttons(self.member_tools,member_actions,start_row=1)
		self.drag=ArchiveDrag(self);self.populate()

	def add_buttons(self, frame: ttk.Frame, actions: tuple[tuple[str,Callable[[],object]],...], start_row: int=0) -> None:
		"""Add the buttons.

		Parameters
		----------
		frame : ttk.Frame
			Container widget for the controls or rendered content.
		actions : tuple[tuple[str, Callable[[], object]], ...]
			Actions used by this operation.
		start_row : int, optional
			Start row used by this operation.
		"""
		frame.columnconfigure((0,1),weight=1)
		for index,(label,command) in enumerate(actions):
			button=IconButton(frame,text='Delete file' if label=='Delete' else label,command=command,image=menu_icon(self,label))
			button.grid(row=start_row+index//2,column=index%2,sticky='ew')
			self.buttons[label]=button

	def wrap_description(self, event: tk.Event) -> None:
		"""Fit the archive description to the available control width.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		width=max(40,event.width-4)
		if int(self.message.cget('wraplength'))!=width:self.message.configure(wraplength=width)

	def selected(self) -> tuple[ArchiveProject | None,str]:
		"""Find the selected item or the active archive's root.

		Returns
		-------
		tuple of ArchiveProject or None and str
			Selected project and project-relative path.
		"""
		for row in self.tree.selection():
			if row in self.entries:return self.entries[row]
		project=self.host.app.active_tab.session.archive
		return project,''

	def update_actions(self, event: tk.Event | None=None) -> None:
		"""Enable membership actions only for a valid selected project.

		Parameters
		----------
		event : tkinter.Event, optional
			Tree selection notification.
		"""
		project,name=self.selected()
		for label,button in self.buttons.items():
			enabled=label in ('New project…','Open project…') or project is not None and (label!='Delete' or bool(name))
			button.state(['!disabled'] if enabled else ['disabled'])
		for label in ('Save project','Save project as…','Add files…','New file…','New folder…','Delete','Rename…','Close project'):
			enabled=project is not None and (label not in ('Delete','Rename…') or bool(name))
			self.context_menu.entryconfigure(label,state='normal' if enabled else 'disabled')

	def popup(self, event: tk.Event) -> str:
		"""Select the pointed item before presenting archive actions.

		Parameters
		----------
		event : tkinter.Event
			Context-menu pointer coordinates.

		Returns
		-------
		str
			Tk propagation stop marker.
		"""
		row=self.tree.identify_row(event.y)
		if row:self.tree.selection_set(row)
		self.update_actions();self.context_menu.tk_popup(event.x_root,event.y_root);return 'break'

	def populate(self) -> None:
		"""Rebuild changed membership while retaining folder expansion and selection."""
		self.drag.cancel()
		previous=set(self.entries);opened={row for row in previous if self.tree.exists(row) and self.tree.item(row,'open')}
		selected=self.tree.selection();self.tree.delete(*self.tree.get_children());self.entries.clear()
		for project in self.host.app.files.archives.projects.values():
			root=str(project.root);self.entries[root]=(project,'')
			self.tree.insert('','end',iid=root,text=('* ' if project.dirty else '')+project.path.name,image=self.icons['typz'],open=root not in previous or root in opened)
			for name in sorted(project.names|project.folders,key=lambda value:(value not in project.folders,value.casefold(),value)):
				parts=PurePosixPath(name).parts;parent=root
				for number,part in enumerate(parts):
					member='/'.join(parts[:number+1]);row=root+'/'+member
					if not self.tree.exists(row):self.tree.insert(parent,'end',iid=row,text=part,image=self.icons[file_icon_key(member,folder=member not in project.names)],open=row in opened)
					self.entries[row]=(project,member);parent=row
		for row in selected:
			if self.tree.exists(row):self.tree.selection_add(row)
		self.message.configure(text='Drop external files to add; drag members to move. Save commits changes.' if self.entries else 'Create a project or open a .typz archive.')
		self.update_actions()

	def open_selected(self) -> str:
		"""Open a member tab or toggle the selected directory.

		Returns
		-------
		str
			Tk propagation stop marker.
		"""
		for row in self.tree.selection():
			project,name=self.entries.get(row,(None,''))
			if project is not None and name in project.names:self.host.app.files.archives.open_member(project,name)
			elif project is not None:self.tree.item(row,open=not self.tree.item(row,'open'))
		return 'break'

	def member_action(self, action: str) -> None:
		"""Use the selected directory as the destination of an add/create action.

		Parameters
		----------
		action : str
			Archive membership action name.
		"""
		project,name=self.selected()
		if project is None:return
		if name in project.names:name=str(PurePosixPath(name).parent);name='' if name=='.' else name
		getattr(self.host.app.files.archives.members,action)(project,name)

	def save_selected(self) -> None:
		"""Save the project even when no editable member tab remains open."""
		project,_=self.selected()
		if project is not None:self.host.app.files.archives.save(project)

	def save_as_selected(self) -> None:
		"""Save an archive copy independently of the currently active file tab."""
		project,_=self.selected()
		if project is not None:self.host.app.files.archives.save_as(project)

	def delete_selected(self) -> str:
		"""Delete a selected file or folder after confirming its affected contents.

		Returns
		-------
		str
			Tk propagation stop marker.
		"""
		project,name=self.selected()
		if project is not None and name:self.host.app.files.archives.members.delete(project,name)
		return 'break'

	def rename_selected(self) -> str:
		"""Rename a selected member while preserving its open tabs.

		Returns
		-------
		str
			Tk propagation stop marker.
		"""
		project,name=self.selected()
		if project is not None and name:self.host.app.files.archives.members.rename(project,name)
		return 'break'

	def close_selected(self) -> None:
		"""Release the selected project after its save/discard checks."""
		project,_=self.selected()
		if project is not None:self.host.app.files.archives.close_project(project)

	def select_member(self, project: ArchiveProject, name: str='') -> None:
		"""Reveal a member or root without rebuilding the tree.

		Parameters
		----------
		project : ArchiveProject
			Owning archive.
		name : str, optional
			File, folder or empty root path.
		"""
		row=str(project.root)+('/'+name if name else '')
		if self.tree.exists(row):self.tree.selection_set(row);self.tree.see(row)
		self.update_actions()

	def select_path(self, path: Path | None) -> None:
		"""Reveal the archive member belonging to an active document tab.

		Parameters
		----------
		path : pathlib.Path or None
			Active document path.
		"""
		project=self.host.app.files.archives.project_for(path)
		if project is not None and path is not None:self.select_member(project,path.relative_to(project.root).as_posix())

	def destroy(self) -> None:
		"""Cancel tree drag timers before destroying the underlying widgets."""
		self.drag.cancel();super().destroy()
