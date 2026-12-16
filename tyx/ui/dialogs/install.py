"""Review per-user installation work before committing any changes."""
from __future__ import annotations
from tyx.ui.completion_dispatch import watch_completion
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from tyx.ui.dialogs.prompts import ModalDialog
from tyx.ui.icons import IconButton
from tyx.ui.dialogs import files as file_dialogs
from tyx.platform.installation import install_paths, install_application
from tyx.platform.maintenance import review_install, review_uninstall, uninstall_application

if TYPE_CHECKING:
	from tyx.ui.app import Application


def report_table(parent: tk.Misc, title: str, columns: tuple[tuple[str,int],...], height: int) -> ttk.Treeview:
	"""Return the report table for the install.

	Parameters
	----------
	parent : tk.Misc
		Parent widget or controller that owns the created resource.
	title : str
		Title shown for the dialog, document or navigation item.
	columns : tuple[tuple[str, int], ...]
		Column definitions used by the table or layout.
	height : int
		Available or requested vertical extent.

	Returns
	-------
	ttk.Treeview
		The report table for the install.
	"""
	frame=ttk.LabelFrame(parent,text=title,padding=3);frame.pack(fill='both',expand=True,pady=4)
	frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
	tree=ttk.Treeview(frame,columns=tuple(name for name,_ in columns),show='headings',height=height)
	for name,width in columns:tree.heading(name,text=name);tree.column(name,width=width,minwidth=60,stretch=name==columns[-1][0])
	tree.grid(row=0,column=0,sticky='nsew')
	vertical=ttk.Scrollbar(frame,command=tree.yview);vertical.grid(row=0,column=1,sticky='ns')
	horizontal=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview);horizontal.grid(row=1,column=0,sticky='ew')
	tree.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
	return tree


class InstallDialog(ModalDialog):
	shortcut_context='dialog'
	uninstalling=False

	def __init__(self, app: Application) -> None:
		"""Initialize the install dialog.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		"""
		self.paths=install_paths();self.windows=self.paths.platform=='win32';self.app=app
		super().__init__(app,'Uninstall TyX' if self.uninstalling else 'Install TyX')
		width=min(1040,max(640,self.winfo_screenwidth()-80));height=min(740,max(420,self.winfo_screenheight()-100))
		self.geometry(f'{width}x{height}');self.minsize(min(720,width),min(480,height))
		self.content.pack_forget();self.actions.pack_forget()
		self.actions.pack(side='bottom',fill='x');self.content.pack(fill='both',expand=True)
		self.future=None;self.timer=None;self.scan_timer=None;self.closed=False;self.plan=None;self.phase='review'
		self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='maintenance')
		location='Windows Start menu' if self.windows else 'Office application menu'
		intro='Remove TyX installation files and its desktop registrations. Python packages and your documents are kept.' if self.uninstalling else f'Install or update TyX for this user in the {location}. Review the interpreter, packages and file changes before Install. Package/version warnings do not block installation; packages are not modified.'
		ttk.Label(self.content,text=intro,wraplength=960,justify='left').pack(fill='x')
		self.python_executable=tk.StringVar(self,value=sys.executable)
		self.remove_settings=tk.BooleanVar(self,value=False)
		python_row=ttk.Frame(self.content);python_row.pack(fill='x',pady=(6,0))
		self.python_entry=ttk.Entry(python_row,textvariable=self.python_executable)
		self.browse_button=IconButton(python_row,text='Browse…',icon_action='open',command=self.choose_python)
		if not self.uninstalling:
			ttk.Label(python_row,text='Python executable:').pack(side='left',padx=(0,6))
			self.python_entry.pack(side='left',fill='x',expand=True);self.browse_button.pack(side='left',padx=4)
		else:
			self.settings_option=ttk.Checkbutton(python_row,text='Also remove saved TyX preferences',variable=self.remove_settings,command=self.schedule_scan)
			self.settings_option.pack(side='left')
		IconButton(python_row,text='Rescan',icon_action='reset',command=self.scan).pack(side='right')
		self.python_info=ttk.Label(self.content,text='Scanning…',wraplength=960,justify='left');self.python_info.pack(fill='x',pady=4)
		self.packages=report_table(self.content,'Python packages (report only)',(('Package',170),('Version',95),('Status',145),('Details',500)),7)
		self.work=report_table(self.content,'Proposed work',(('Kind',120),('Action',95),('Target',510),('Details',300)),9)
		self.status=ttk.Label(self.content,text='Scanning…',wraplength=960,justify='left');self.status.pack(fill='x',pady=4)
		self.install_button=IconButton(self.actions,text='Uninstall' if self.uninstalling else 'Install',icon_action='delete' if self.uninstalling else 'save',command=self.install)
		self.install_button.pack(side='left',padx=3);self.install_button.state(['disabled'])
		if self.windows and not self.uninstalling:
			self.start_menu_button=IconButton(self.actions,text='Open Start-menu folder',icon_action='open',command=self.open_start_menu_folder)
			self.start_menu_button.pack(side='left',padx=3);self.start_menu_button.state(['disabled'])
		self.cancel_button=IconButton(self.actions,text='Cancel',command=self.cancel);self.cancel_button.pack(side='right',padx=3)
		self.initial_focus=self.cancel_button
		self.python_trace=self.python_executable.trace_add('write',lambda *args:self.schedule_scan())
		self.scan()

	def open_start_menu_folder(self) -> None:
		"""Open the start menu folder."""
		import os
		try:os.startfile(str(self.paths.desktop.parent))
		except OSError as error:self.status.configure(text='Could not open the Start-menu folder: '+str(error))

	def choose_python(self) -> None:
		"""Choose an interpreter while reporting invalid paths in the dialog."""
		value=self.python_executable.get().strip().strip('"')
		try:
			path=Path(value).expanduser() if value else None
			choice=file_dialogs.askopenfilename(parent=self,title='Choose Python executable',initialdir=path.parent if path else Path.home(),initialfile=path.name if path else ('python.exe' if self.windows else 'python3'),filetypes=([('Executables','*.exe')] if self.windows else [])+[('All files','*')])
		except (OSError, ValueError, RuntimeError) as error:
			self._cancel_review()
			self.plan=None
			self.install_button.state(['disabled'])
			self.status.configure(text=str(error))
			return
		if choice:self.python_executable.set(choice)

	def _cancel_review(self) -> None:
		"""Cancel obsolete review work and invalidate its pending callbacks."""
		if self.future is not None:
			self.future.cancel()
			self.future=None
		for name in ('timer', 'scan_timer'):
			timer=getattr(self, name)
			if timer is not None:
				self.after_cancel(timer)
				setattr(self, name, None)

	def schedule_scan(self) -> None:
		"""Schedule the scan."""
		if self.phase=='commit':return
		self.plan=None;self.install_button.state(['disabled'])
		if self.scan_timer is not None:self.after_cancel(self.scan_timer)
		self.scan_timer=self.after(350,self.scan)

	def scan(self) -> None:
		"""Scan the install dialog."""
		if self.closed or self.phase=='commit':return
		self.phase='review'
		self.python_entry.state(['!disabled']);self.browse_button.state(['!disabled'])
		if hasattr(self,'settings_option'):self.settings_option.state(['!disabled'])
		self._cancel_review()
		self.plan=None;self.install_button.state(['disabled']);self.status.configure(text='Scanning; no installation files are being changed…')
		self.review_choice=(self.python_executable.get(),self.remove_settings.get())
		if self.uninstalling:self.future=self.pool.submit(review_uninstall,paths=self.paths,settings=self.app.preferences.path if self.remove_settings.get() else None)
		else:self.future=self.pool.submit(review_install,self.python_executable.get(),paths=self.paths)
		watch_completion(self,self.future,self.poll)

	def install(self) -> None:
		"""Install the install dialog."""
		if self.closed or self.future is not None or self.plan is None or self.phase=='commit':return
		self.phase='commit';self.install_button.state(['disabled']);self.cancel_button.state(['disabled'])
		self.python_entry.state(['disabled']);self.browse_button.state(['disabled'])
		if self.uninstalling:
			self.settings_option.state(['disabled'])
			self.previous_suspended=self.app.preferences.store.suspended
			if self.plan.settings is not None:self.app.preferences.store.suspended=True
			self.future=self.pool.submit(uninstall_application,self.plan)
		else:self.future=self.pool.submit(install_application,python_executable=str(self.plan.python),plan=self.plan)
		self.status.configure(text='Uninstalling…' if self.uninstalling else 'Installing…');watch_completion(self,self.future,self.poll)

	def accept(self) -> None:
		"""Confirm the current install dialog selection."""
		if self.focus_get() is self.cancel_button:self.cancel()
		elif self.focus_get() is self.python_entry:self.scan()
		else:self.install()

	def poll(self, completed) -> None:
		"""Collect completed install dialog work and dispatch pending results."""
		self.timer=None
		if self.closed:return
		if completed is not self.future:return
		future=self.future;self.future=None
		try:
			result=future.result()
			if self.phase=='review':
				if self.review_choice!=(self.python_executable.get(),self.remove_settings.get()):self.scan();return
				self.plan=result
				self.packages.delete(*self.packages.get_children());self.work.delete(*self.work.get_children())
				if result.report is not None:
					self.python_info.configure(text=f'Launcher Python: {result.python}\nDetected: {result.report.detected} — Python {result.report.version}')
					for package in result.report.packages:self.packages.insert('','end',values=(package.name,package.version,package.status,package.detail))
					warnings='\n'.join(message[:220] for message in result.report.warnings[:2])
				else:
					self.python_info.configure(text=f'Current Python: {result.python} (not removed)')
					self.packages.insert('','end',values=('All packages','','Keep','No packages will be removed.'));warnings=''
				for item in result.work:self.work.insert('','end',values=(item.kind,item.action,item.target,item.detail))
				if self.uninstalling and result.settings is None:
					for item in self.app.preferences.configuration_files():self.work.insert('','end',values=('Preferences','Keep',str(item.path),'Enable the checkbox above to remove saved preferences.'))
				self.status.configure(text=('Warnings (you may continue): '+warnings) if warnings else 'Review complete. No changes are made until you choose '+('Uninstall.' if self.uninstalling else 'Install.'))
				self.install_button.state(['!disabled'])
			else:
				if self.uninstalling:
					settings_paths={item.path for item in self.app.preferences.configuration_files()}
					removed_settings=self.plan.settings is not None and (bool(settings_paths.intersection(result.removed)) or all(not path.exists() and not path.is_symlink() for path in settings_paths))
					self.app.preferences.store.suspended=removed_settings or self.previous_suspended
					message='Uninstalled TyX-specific files. Python packages and documents were left alone. Close this running instance when finished.'
				else:
					self.app.preferences.store.suspended=False
					message=f'Installed TyX.\nPython executable: {result.python}'
					if self.windows:
						message+=f'\nStart-menu shortcut: {result.paths.desktop}\nFind TyX under Start → All apps, or open its Start-menu folder below.'
						self.start_menu_button.state(['!disabled'])
					else:message+='\nOpen it from the Office application menu.'
				if result.notices:
					for notice in result.notices:self.work.insert('','end',values=('Notice','Warning','',notice))
					message+=f'\n{len(result.notices)} warning(s); see the work table for details.'
				self.status.configure(text=message);self.phase='done';self.cancel_button.configure(text='Close');self.cancel_button.state(['!disabled'])
		except Exception as error:
			if self.uninstalling and self.phase=='commit':self.app.preferences.store.suspended=self.previous_suspended
			self.status.configure(text='Could not complete '+self.phase+':\n'+str(error));self.phase='review';self.plan=None
			self.cancel_button.state(['!disabled']);self.python_entry.state(['!disabled']);self.browse_button.state(['!disabled'])

	def cancel(self) -> None:
		"""Cancel the current install dialog operation."""
		if self.phase!='commit':self.destroy()

	def destroy(self) -> None:
		"""Destroy the install dialog and release its resources."""
		if self.closed:return
		self.closed=True
		self._cancel_review()
		self.python_executable.trace_remove('write',self.python_trace)
		self.pool.shutdown(wait=False,cancel_futures=True)
		super().destroy();self.python_executable=None;self.remove_settings=None


class UninstallDialog(InstallDialog):
	uninstalling=True
