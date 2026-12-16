"""Named build selection, background compilation and generated PDF tabs."""
from __future__ import annotations
from io import StringIO
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from concurrent.futures import Future
from tyx.ui.dialogs.prompts import messagebox
from tyx.ui.completion_dispatch import gui_notifier, watch_completion

if TYPE_CHECKING:
	from tyx.services.build import BuildRunner
	from tyx.services.native_build import NativeBuildRunner
	from tyx.ui.app import Application
	from tyx.ui.menus import Menu
	from tyx.ui.workspace.view import DocumentView


class BuildController:
	"""Coordinate configurations and both build execution backends.

	Parameters
	----------
	app : Application
		Workspace and settings owner.
	runner : BuildRunner or None, optional
		Injected shell-command runner; otherwise created on first use.
	"""
	def __init__(self, app: Application, runner: BuildRunner | None = None) -> None:
		"""Initialize the build controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		runner : BuildRunner or None, optional
			Preexisting shell runner.
		"""
		self.app=app
		self._runner: BuildRunner | None=None
		self._native: NativeBuildRunner | None=None
		if runner is not None:self.runner=runner
		self.configuration=tk.StringVar(app,value=app.preferences.active_build_configuration)
		self.selector: ttk.Combobox | None=None;self.configuration_menu: Menu | None=None
		self.results: tempfile.TemporaryDirectory[str] | None=None
		self.outputs: dict[tuple[Path,str],Path]={};self.result_sources: dict[Path,tuple[Path,bool]]={}
		self._output=StringIO();self._panel_buffer: StringIO | None=None;self._panel_offset=0

	@property
	def runner(self) -> BuildRunner:
		"""Create the shell runner and its output notification only on demand."""
		if self._runner is None:
			from tyx.services.build import BuildRunner
			self.runner=BuildRunner(retain_output=False)
		return self._runner

	@runner.setter
	def runner(self, value: BuildRunner) -> None:
		"""Connect an explicitly supplied shell runner to GUI output delivery."""
		self._runner=value
		value.notify_output=gui_notifier(self.app,self.flush_output)

	@property
	def native(self) -> NativeBuildRunner:
		"""Create the native compiler backend only for native build work."""
		if self._native is None:
			from tyx.services.native_build import NativeBuildRunner
			self._native=NativeBuildRunner()
		return self._native

	@property
	def output(self) -> str:
		"""Return the output for the build controller.

		Returns
		-------
		str
			The output for the build controller.
		"""
		return self._output.getvalue()

	@output.setter
	def output(self, value: str) -> None:
		"""Set the output on the owning view or controller.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.
		"""
		self._output=StringIO();self._output.write(value);self._panel_buffer=None

	@property
	def busy(self) -> bool:
		"""Report running shell or native work.

		Returns
		-------
		bool
			Whether a build is in progress.
		"""
		return (self._runner is not None and self._runner.future is not None) or (self._native is not None and self._native.busy)

	def create_selector(self, toolbar: ttk.Frame) -> None:
		"""Place a synchronized configuration dropdown beside Build.

		Parameters
		----------
		toolbar : tkinter.ttk.Frame
			Main application toolbar.
		"""
		self.selector=ttk.Combobox(toolbar,textvariable=self.configuration,state='readonly' if self.app.preferences.build_configurations else 'disabled',width=16,values=tuple(self.app.preferences.build_configurations))
		self.selector.pack(side='left',padx=(1,4));self.selector.bind('<<ComboboxSelected>>',lambda event:self.select_configuration(self.configuration.get()))

	def create_configuration_menu(self, menu: Menu) -> None:
		"""Populate radio actions that share the toolbar selection variable.

		Parameters
		----------
		menu : Menu
			Configuration submenu under Build.
		"""
		self.configuration_menu=menu;self.refresh_configurations()

	def refresh_configurations(self) -> None:
		"""Refresh selectors after preferences changes without rebuilding the UI."""
		self.configuration.set(self.app.preferences.active_build_configuration)
		if self.selector is not None and self.selector.winfo_exists():self.selector.configure(values=tuple(self.app.preferences.build_configurations),state='readonly' if self.app.preferences.build_configurations else 'disabled')
		menu=self.configuration_menu
		if menu is not None:
			with menu.batch_update():
				if menu.index('end') is not None:menu.delete(0,'end')
				for name in self.app.preferences.build_configurations:menu.add_radiobutton(label=name,icon_label='Profile '+name,variable=self.configuration,value=name,command=lambda value=name:self.select_configuration(value))

	def select_configuration(self, name: str) -> None:
		"""Persist a selection and apply its preview settings immediately.

		Parameters
		----------
		name : str
			Existing named configuration.
		"""
		previous=self.app.preferences.snapshot().build
		try:self.app.preferences.save(active_build_configuration=name)
		except (OSError,ValueError) as error:
			self.configuration.set(previous.active_build_configuration);messagebox.showerror('Cannot select build configuration',str(error),parent=self.app);return
		self.configuration.set(name);prefs=self.app.preferences
		self.app.renderer.configure(prefs.render_threads)
		if (previous.preview_root,previous.render_figures,previous.render_inline_commands)!=(prefs.preview_root,prefs.render_figures,prefs.render_inline_commands):self.app.refresh_figure_previews()
		self.app.status.set(f'Build configuration: {name}')

	def is_generated(self, path: Path | None) -> bool:
		"""Identify temporary build PDFs so they do not enter recent-file history.

		Parameters
		----------
		path : pathlib.Path or None
			Candidate file path.

		Returns
		-------
		bool
			Whether this controller owns the generated file.
		"""
		return path in self.result_sources

	def source(self) -> tuple[Path | None,bool]:
		"""Resolve the active source, archive or generated PDF's original source.

		Returns
		-------
		tuple of pathlib.Path or None and bool
			Source path and whether it is a project archive.
		"""
		tab=self.app.active_tab
		if tab.session.archive is not None:return tab.session.archive.path,True
		path=tab.document.path
		return self.result_sources[path] if path in self.result_sources else (path,False)

	def can_build(self, view: DocumentView) -> bool:
		"""Allow rebuilding archives and generated PDFs alongside editable sources.

		Parameters
		----------
		view : DocumentView
			Active pane.

		Returns
		-------
		bool
			Whether Build should be enabled.
		"""
		return not self.busy and (not view.document.read_only or view.session.archive is not None or self.is_generated(view.document.path))

	def build_archive(self) -> None:
		"""Build an archive PDF using the selected configuration."""
		if self.busy:return
		if not self.source()[1]:messagebox.showinfo('Build archive','Select an archive member or its generated PDF first.',parent=self.app);return
		self.start_native()

	def build_document(self) -> None:
		"""Execute the currently selected configuration's build method."""
		if self.busy:return
		if self.app.preferences.build_method=='typst':self.start_native();return
		if self.source()[1]:
			messagebox.showinfo('Archive build','Choose a python-typst configuration or Build → Build archive.',parent=self.app);return
		if not self.app.preferences.build_command.strip():
			self.app.show_preferences('Build')
			if self.app.preferences.build_method=='typst':self.start_native();return
			if not self.app.preferences.build_command.strip():return
		if not self.app.save_all():return
		try:
			document=self.app.document
			if self.is_generated(document.path):
				from tyx.core.document import Document
				path,_=self.source();document=Document(path=path)
			from tyx.services.build import build_spec
			command,directory=build_spec(self.app.preferences.build_command,self.app.preferences.build_directory,document)
			self.runner.start(command,directory)
		except (OSError,ValueError,RuntimeError) as error:messagebox.showerror('Cannot build',str(error),parent=self.app);return
		self.output=f'$ {command}\nDirectory: {directory}\n\n';self.started()

	def start_native(self) -> None:
		"""Save the target and start its isolated native compiler job."""
		path,archive=self.source();digest=None;root=None
		argument_text=self.app.preferences.archive_typst_arguments if archive else ''
		from tyx.settings.archive_arguments import archive_arguments
		try:arguments=archive_arguments(argument_text)
		except ValueError as error:messagebox.showerror('Cannot build',str(error),parent=self.app);return
		if archive:
			project=self.app.files.archives.projects.get(path)
			if project is not None:
				if not self.app.files.archives.save(project):return
				path=project.path;digest=project.digest
		else:
			if not self.app.save_all():return
			path,_=self.source()
		try:
			if path is None:raise ValueError('Save the source document before building.')
			if not archive:
				if path.suffix.lower()!='.typ':raise ValueError('Native builds require a Typst source or archive project.')
				from tyx.core.document import Document
				from tyx.services.build import working_directory
				root=working_directory(self.app.preferences.preview_root,Document(path=path))
			if self.results is None:self.results=tempfile.TemporaryDirectory(prefix='tyx-pdfs-',ignore_cleanup_errors=True)
			key=(path,self.app.preferences.active_build_configuration)
			if key not in self.outputs:
				folder=(Path(self.results.name)/str(len(self.outputs))).resolve();folder.mkdir()
				self.outputs[key]=folder/(path.stem+'.pdf')
			output=self.outputs[key];self.result_sources[output]=(path,archive)
			self.native.start(path,output,archive=archive,root=root,digest=digest,archive_arguments=arguments)
		except (OSError,ValueError,RuntimeError) as error:messagebox.showerror('Cannot build',str(error),parent=self.app);return
		backend='Typst CLI' if arguments else 'python-typst'
		options=f'\nArguments: {argument_text}' if arguments else ''
		self.output=f'{backend} [{self.app.preferences.active_build_configuration}]\nSource: {path}{options}\n\n';self.started()

	def started(self) -> None:
		"""Show shared progress for either execution backend."""
		self.app.toolbar_buttons['Build'].state(['disabled']);self.app.status.set('Building…');self.app.show_build_output()
		future=(self._runner.future if self._runner is not None else None) or (self._native.future if self._native is not None else None)
		if future is not None:watch_completion(self.app,future,self.completed)

	def flush_output(self) -> None:
		"""Display shell output as soon as the reader publishes it."""
		if self._runner is None:return
		chunk=self._runner.drain()
		if chunk:
			self._output.write(chunk)
			self.app.update_build_output()

	def completed(self, future: Future) -> None:
		"""Consume the active build completion, ignoring stale callbacks."""
		if (self._runner is not None and future is self._runner.future) or (self._native is not None and future is self._native.future):self.poll()

	def stop(self) -> None:
		"""Stop either execution backend through the same menu and panel action."""
		if self._runner is not None:self._runner.stop()
		if self._native is not None:self._native.stop()
		if self.busy:self.app.status.set('Stopping build…')

	def update_build_output(self) -> None:
		"""Update the build output."""
		panel=self.app.dock_host.panels.get('build_output')
		if panel is None or panel.position=='hidden':return
		if self._panel_buffer is self._output:
			self._output.seek(self._panel_offset);panel.append_output(self._output.read())
		else:panel.set_output(self.output);self._panel_buffer=self._output
		self._panel_offset=self._output.tell()

	def poll(self) -> None:
		"""Collect completed build controller work and dispatch pending results."""
		built=self._runner.poll() if self._runner is not None else None
		chunk=self._runner.drain() if self._runner is not None else ""
		native=self._native.poll() if self._native is not None else None
		if chunk:self._output.write(chunk)
		if built is not None:
			code,_=built;self._output.write(f'\nProcess exited with status {code}.\n')
			self.app.status.set('Build succeeded.' if code==0 else f'Build failed (exit {code}); see View → Panels → Show Build output.')
		if native is not None:
			self._output.write(native.message+'\n');self.app.status.set('Build succeeded.' if native.code==0 else 'Build stopped.' if native.code==130 else 'Build failed; see View → Panels → Show Build output.')
			if native.code==0 and native.output is not None:
				tab=next((leaf.view.owner_doc for leaf in self.app.workspace.leaves() if leaf.view.document.path==native.output),None)
				if tab is None:tab=self.app.open_path(native.output)
				if tab is not None and tab.session.backend is not None:tab.session.backend.reload()
		if built is not None or native is not None:self.app.toolbar_buttons['Build'].state(['!disabled'] if self.can_build(self.app.active_view) else ['disabled'])
		if chunk or built is not None or native is not None:self.app.update_build_output()

	def close(self) -> None:
		"""Stop background work and release all session-owned PDF files."""
		future=self._native.future if self._native is not None else None
		if self._runner is not None:self._runner.close()
		if self._native is not None:self._native.close()
		if self.results is not None:
			results=self.results;self.results=None
			if future is not None:future.add_done_callback(lambda result:results.cleanup())
			else:results.cleanup()
		self.outputs.clear();self.result_sources.clear()
