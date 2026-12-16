"""Assemble the Tk application and coordinate its lifecycle."""
from __future__ import annotations
from tyx.ui.application_api import ApplicationAPI
from dataclasses import replace
from tyx.ui.preview.controller import PreviewController
from tyx.ui.controllers.references import ReferenceController
from tyx.ui.controllers.files import FileController
from tyx.ui.controllers.workspace import WorkspaceController
from tyx.ui.controllers.appearance import AppearanceController
from tyx.ui.controllers.build import BuildController
from tyx.ui.controllers.layout import MainWindowLayout
from typing import Iterator, TYPE_CHECKING
from concurrent.futures import Future

if TYPE_CHECKING:
	from tyx.ui.splash.process import SplashProcess
	from tyx.application.startup import StartupResources
	from tyx.core.source_types import Span
	import tyx.ui.components.body_preview
	import tyx.ui.components.fragments
	import tyx.ui.panels.docking
	import tyx.ui.panels.find
	import tyx.ui.panels.navigation
	import tyx.ui.git_dialog
	import tyx.ui.git_history
	import tyx.ui.controllers.external_files
	import tyx.ui.components.folded
	import tyx.ui.dialogs.help
	import tyx.ui.menus
	import tyx.ui.dialogs.preferences
	import tyx.core.project
	import tyx.services.rendering
	import tyx.application.startup
	import tyx.core.syntax

from types import ModuleType


from pathlib import Path
import tkinter as tk
from tkinter import ttk
from tyx.ui.dialogs.prompts import messagebox


from tyx.ui.editor.text import WritingText
from tyx.services.rendering import Renderer
from tyx.settings.preferences import Preferences
from tyx.ui.workspace.view import DocumentTab
from tyx.ui.splash.icon import set_window_icon
from tyx.ui.editor.editing import ComponentController


def __getattr__(name: str) -> ModuleType:
	# Preserve the public dialog alias without importing unused dialog code at launch.
	"""Resolve a delegated or lazily provided attribute by name.

	Parameters
	----------
	name : str
		Name of the requested item, field or resource.

	Returns
	-------
	ModuleType
		Value produced by the requested operation.
	"""
	if name=='filedialog':
		from tyx.ui.dialogs import files as file_dialogs
		return file_dialogs
	raise AttributeError(name)


class Application(ApplicationAPI, ComponentController, tk.Tk):
	"""Tabbed editor with ordinary Typst source and independent navigation docks.

	Parameters
	----------
	path : str, pathlib.Path or sequence, optional
		Document path or paths to open; omitted values create an untitled
		document.
	_startup_resources : StartupResources, optional
		Already-running startup discovery tasks to adopt.
	_startup_splash : SplashProcess, optional
		Existing splash process receiving startup progress milestones.
	render_threads : int, optional
		Rendering thread override; omitted values use the saved preference.
	"""

	def __init__(self, path: str | Path | None=None,*,_startup_resources: StartupResources | None=None,_startup_splash: SplashProcess | None=None,render_threads: int | None=None) -> None:
		"""Initialize the application.

		Parameters
		----------
		path : str | Path | None, optional
			Filesystem path of the file or directory being processed.
		_startup_resources : StartupResources | None, optional
			Startup resources used by this operation.
		_startup_splash : SplashProcess | None, optional
			Startup splash used by this operation.
		render_threads : int | None, optional
			Render threads used by this operation.
		"""
		self._starting=True
		self._render_threads = render_threads
		self._startup_splash = _startup_splash
		if _startup_resources is not None:
			self._initialize(path,_startup_resources);return
		from tyx.application.startup import StartupResources
		with StartupResources() as resources:self._initialize(path,resources)

	def _initialize(self,path: str | Path | None,resources: tyx.application.startup.StartupResources) -> None:
		"""Initialize the application.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.
		resources : tyx.application.startup.StartupResources
			Resources used by this operation.
		"""
		import sys
		if sys.platform=='win32':
			from tyx.platform.application_identity import set_windows_app_id
			try:set_windows_app_id()
			except OSError:pass
		super().__init__(baseName="tyx",className="TyX")
		self._startup_bounds = None
		if self._startup_splash is not None and hasattr(self._startup_splash,'placement'):
			self._startup_bounds=self._startup_splash.placement(timeout=0)
			if self._startup_bounds is not None:self.withdraw()
		self.startup_progress(32,'Preparing the workspace...')
		from tyx.platform.native_window import NativeWindow
		self.native_window = NativeWindow(self)
		self.title("TyX")
		set_window_icon(self)
		self.set_startup_geometry(1120,760)
		self.minsize(760, 480)
		self.root_application = self
		self.reveal_timers = set()
		self.poll_id = None
		self.preferences = Preferences()
		from tyx.ui.shared_images import SharedImages
		self.shared_images=SharedImages(self)
		self.previews = PreviewController(self, Renderer(workers=self.preferences.render_threads if self._render_threads is None else self._render_threads))
		self.builds = BuildController(self)
		self.references = ReferenceController(self)
		self.files = FileController(self)
		self.workspace_controller = WorkspaceController(self)
		from tyx.ui.controllers.git_status import GitStatus
		self.git_status=GitStatus(self)
		self.appearance = AppearanceController(self)
		self.layout_builder = MainWindowLayout(self)
		self.status = tk.StringVar(value="Ready. Open a .typ document or start writing.")
		from tyx.ui.shortcuts import ShortcutManager
		self.spell_service = None
		self._spelling_future = None
		self.spell_enabled = tk.BooleanVar(value=self.preferences.spell_enabled)
		self.spell_language = ''
		self.shortcuts = ShortcutManager(self)
		self.inline_commands = self.preferences.inline_commands
		self.editor_background = self.preferences.editor_background
		self.editor_colors = self.preferences.editor_colors.copy()
		self.toolbar_display = tk.StringVar(value=self.preferences.toolbar_display)
		self.toolbar_visible = tk.BooleanVar(value=self.preferences.toolbar_visible)
		self.toolbar_location_locked=tk.BooleanVar(self,value=self.preferences.toolbars_locked)
		self.style = ttk.Style(self)
		self.startup_progress(50,'Applying the appearance...')
		self.kde_theme = None
		try:
			self.appearance.prepare_theme(self.preferences.theme or 'TyX')
			self.style.theme_use(self.preferences.theme or 'TyX')
		except ValueError:
			self.appearance.prepare_theme('TyX')
			self.style.theme_use('TyX')
		from tyx.ui.themes.surfaces import ThemeSurfaces
		self.theme_surfaces = ThemeSurfaces(self,self.style)
		from tyx.ui.editor.colors import configure_editor_styles
		configure_editor_styles(self)
		from tyx.ui.workspace.toolbar import initialize_toolbar_styles
		initialize_toolbar_styles(self)
		self.bind('<<ThemeChanged>>',lambda event:initialize_toolbar_styles(self) if event.widget is self else None,add=True)
		self.bind('<<ThemeChanged>>',lambda event:configure_editor_styles(self) if event.widget is self else None,add=True)
		self.project_documents = []
		self.next_document_identity = 0
		self.active_tab = DocumentTab(self)
		self.active_view = self.active_tab
		self.workspace_controller.model.add(self.active_tab.session)
		self.last_session = self.active_tab
		self.zoom_value = tk.DoubleVar(value=self.active_tab.zoom)
		self.zoom_text = tk.StringVar(value=f'{self.active_tab.zoom}%')
		self.zoom_timer = None
		self.zoom_wheel_remainder = 0.0
		self.navigation_token = 0
		self.navigation_timers = set()
		self.startup_progress(65,'Preparing menus and panels...')
		self.setup_menu()
		# The custom menu lives inside the client area; preserve the editor's
		# previous initial viewport instead of taking this height from it.
		self.set_startup_geometry(1120,812+int(self.menu_widget.canvas.cget('height')))
		self.setup_widgets()
		if self.spell_enabled.get():self.ensure_spelling()
		from tyx.ui.controllers.file_drop import FileDropController
		self.file_drops=FileDropController(self)
		from tyx.platform.global_menu import GlobalMenu
		self.global_menu = GlobalMenu(self,self.menu_widget)
		self.protocol("WM_DELETE_WINDOW", self.close)
		if self._startup_bounds is not None:self.deiconify()
		if path:
			paths=[path] if isinstance(path,(str,Path)) else list(path)
			for number,item in enumerate(paths):
				self.startup_progress(80+15*number/max(1,len(paths)),f'Opening {Path(item).name}...')
				self.open_path(item)
		if not self.editor.projection_ready:
			self.changed(0)
		self._starting=False
		self.references.schedule_deferred_index()
		self.files.start_watching()
		self.startup_progress(100,'Ready to write')
		self._startup_splash=None


	def ensure_spelling(self, *, wait: bool=False) -> None:
		"""Discover dictionaries on demand, delivering results on the GUI thread.

		Parameters
		----------
		wait : bool, optional
			Wait only for an explicit request that needs the dictionary list.
		"""
		if self.spell_service is not None:return
		if self._spelling_future is None:
			from concurrent.futures import ThreadPoolExecutor
			from tyx.application.startup import load_spelling
			from tyx.ui.completion_dispatch import dispatcher_for
			pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='dictionary-discovery')
			self._spelling_future=pool.submit(load_spelling)
			pool.shutdown(wait=False)
			dispatcher_for(self).watch(self._spelling_future,self.spelling_ready)
		if wait:self.spelling_ready(self._spelling_future)

	def spelling_ready(self, future: Future) -> None:
		"""Install a discovered spelling service if the request is still current."""
		if getattr(self,'_closing',False) or future is not self._spelling_future:return
		self._spelling_future=None
		try:self.spell_service=future.result()
		except Exception as error:
			self.status.set(f'Dictionary discovery failed: {error}');return
		preferred=self.preferences.spell_language
		self.spell_language=preferred if preferred in self.spell_service.languages else self.spell_service.default_language()
		self.refresh_spelling()

	def startup_progress(self,value: int,message: str) -> None:
		"""Report application startup progress to the splash process.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		message : str
			User-facing or diagnostic message for the operation.
		"""
		if self._startup_splash is not None:
			self._startup_splash.progress(value,message)

	def set_startup_geometry(self,width: int,height: int) -> None:
		"""Set the startup geometry.

		Parameters
		----------
		width : int
			Available or requested horizontal extent.
		height : int
			Available or requested vertical extent.
		"""
		if self._startup_bounds is None:
			self.geometry(f'{width}x{height}');return
		x,y,available_width,available_height=self._startup_bounds
		width=min(width,max(760,available_width-40))
		height=min(height,max(480,available_height-80))
		left=x+(available_width-width)//2;top=y+(available_height-height)//2
		self.geometry(f'{width}x{height}+{left}+{top}')

	# Explicit active-view properties keep their result types visible to tools.


	def open_component(self,span: Span) -> None:
		"""Open the component.

		Parameters
		----------
		span : Span
			Half-open source range identifying the affected construct.
		"""
		return self.active_view.open_component(span)

	def cancel_equation(self) -> str:
		"""Cancel the equation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.active_view.cancel_equation()

	def finish_draft(self, *, confirm: bool=True) -> bool:
		"""Finish component edits, optionally asking whether to keep them.

		Parameters
		----------
		confirm : bool, optional
			Ask before applying or discarding edits; saves apply them directly.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.active_view.finish_draft(confirm=confirm)

	def toggle_source(self) -> None:
		"""Toggle the source."""
		if self.document.read_only or not self.active_view.supports_source_mode:return
		return self.active_view.toggle_source()

	def navigate_source(self,start: int,end: int | None=None) -> None:
		"""Navigate the source.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		end : int | None, optional
			Exclusive end of the affected range.
		"""
		return self.active_view.navigate_source(start,end)

	def sessions(self) -> Iterator[tyx.ui.components.fragments.FragmentSession|DocumentTab]:
		"""Return the sessions for the application.

		Yields
		------
		tyx.ui.components.fragments.FragmentSession | DocumentTab
			The sessions for the application.
		"""
		yield from self.active_view.sessions()

	def render_sessions(self) -> Iterator[tyx.ui.components.fragments.FragmentSession|tyx.ui.components.folded.ReadOnlyPreview|DocumentTab]:
		"""Render the sessions.

		Yields
		------
		tyx.ui.components.fragments.FragmentSession | tyx.ui.components.folded.ReadOnlyPreview | DocumentTab
			Successive values produced by this traversal or managed operation.
		"""
		for tab in self.tabs:
			for view in tab.views:yield from view.render_sessions()

	def all_sessions(self) -> Iterator[DocumentTab]:
		"""Return the all sessions for the application.

		Yields
		------
		DocumentTab
			The all sessions for the application.
		"""
		for tab in self.tabs:
			for view in tab.views:yield from view.sessions()


	def document_break_group(self) -> None:
		"""Finish the current undo coalescing group."""
		self.document._group = None

	def changed(self,cursor: int=0) -> None:
		"""Propagate application changes to dependent state and views.

		Parameters
		----------
		cursor : int, optional
			Parser position or token cursor used to read source.
		"""
		self.document_changed(self.active_view,cursor)


	@staticmethod
	def release_equation_photo(event: tk.Event) -> None:
		"""Release the equation photo.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		widget = event.widget
		widget._equation_photo = widget._equation_photo_key = None
		widget._equation_image_name = ''


	def request_work_poll(self) -> None:
		"""Schedule completion delivery only when work has been requested."""
		if not getattr(self, '_closing', False) and getattr(self, 'poll_id', None) is None:
			self.poll_id = self.after_idle(self.poll)

	def poll(self) -> None:
		"""Collect completed application work and dispatch pending results."""
		self.poll_id = None
		if getattr(self, '_closing', False): return
		self.shared_images.prune()
		busy = self.previews.poll()
		self.update_reference_access()
		renderer = self.previews.renderer
		if renderer.active is not None:
			future = renderer.active[1]
			if getattr(self, '_preview_completion', None) is not future:
				from tyx.ui.completion_dispatch import watch_completion
				self._preview_completion = future
				def completed(result):
					if self._preview_completion is result:
						self._preview_completion = None
						self.request_work_poll()
				watch_completion(self, future, completed)
		else:
			self._preview_completion = None
		if self.poll_id is None and busy and (renderer.active is None or self.previews.cached_waiting):
			self.poll_id = self.after_idle(self.poll)


	def command_focus(self) -> tk.Misc | None:
		# Keep editor targeting while a desktop menu owns native focus.
		"""Return the command focus for the application.

		Returns
		-------
		tk.Misc | None
			The command focus for the application.
		"""
		return self.focus_get() or getattr(self,'_menu_command_focus',None)

	def clipboard_command(self, event: str) -> None:
		"""Dispatch a clipboard action to the focused editable widget.

		Parameters
		----------
		event : str
			Event that triggered this handler; omitted for a direct call.
		"""
		widget = self.command_focus()
		if widget is self.editor and event == "<<SelectAll>>":
			self.editor.select_all()
		elif isinstance(widget, (tk.Text, tk.Entry, ttk.Entry)):
			widget.event_generate(event)


	def queue_reveal(self, widget: tk.Text) -> None:
		"""Queue the reveal.

		Parameters
		----------
		widget : tk.Text
			Widget to configure, inspect or associate with the operation.
		"""
		def reveal() -> None:
			"""Reveal the queue reveal."""
			self.reveal_timers.discard(timer)
			self.reveal_widget(widget)
		timer = self.after(1, reveal)
		self.reveal_timers.add(timer)

	def reveal_widget(self, widget: tk.Widget) -> None:
		"""Scroll containing text views so a nested editor's caret is visible.

		Parameters
		----------
		widget : tkinter.Widget
			Widget whose appearance, geometry or bindings are updated.
		"""
		if not widget.winfo_exists():
			return
		self.update_idletasks()
		parent = widget.master
		while parent is not None:
			if isinstance(parent, WritingText):
				box = widget.bbox("insert") if isinstance(widget, tk.Text) and widget.winfo_height() > parent.winfo_height() - 12 else None
				top = widget.winfo_rooty() + (box[1] if box else 0)
				bottom = top + (box[3] if box else widget.winfo_height())
				visible_top = parent.winfo_rooty() + 6
				visible_bottom = visible_top + parent.winfo_height() - 12
				delta = bottom - visible_bottom if bottom > visible_bottom else min(0, top - visible_top)
				if delta:
					total = parent.count("1.0", "end", "ypixels")
					if total and total[0]:
						parent.yview_moveto(parent.yview()[0] + delta / total[0])
						self.update_idletasks()
			parent = getattr(parent, "master", None)

	def undo(self) -> str:
		"""Undo the application.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.active_session().undo_local()

	def redo(self) -> str:
		"""Redo the application.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.active_session().undo_local(True)

	def insert_text(self, value: str) -> int | None:
		"""Insert the text.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		int | None
			Result of the operation, or None when no value is available.
		"""
		if self.document.read_only:return None
		session = self.active_session()
		return ComponentController.insert_text(session, value)

	def insert_equation(self, display: bool=True) -> str:
		"""Insert the equation.

		Parameters
		----------
		display : bool, optional
			Whether to enable display for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.document.read_only or not self.active_view.typst_commands:return 'break'
		session = self.active_session()
		return ComponentController.insert_equation(session, display)


	def show_panel(self,name: str) -> tyx.ui.panels.docking.DockPanel:
		"""Show the panel.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		tyx.ui.panels.docking.DockPanel
			Value produced by the requested operation.
		"""
		panel = self.dock_host.ensure_panel(name)
		if panel.position=='hidden':
			panel.dock(panel.last_edge)
		if panel.floating:
			panel.tk.call('wm','deiconify',panel._w)
			panel.lift()
		return panel

	@property
	def find_panel(self) -> tyx.ui.panels.find.FindPanel:
		"""Construct the find panel when explicitly requested."""
		return self.dock_host.ensure_panel('find_replace')

	@property
	def build_panel(self) -> tyx.ui.panels.navigation.BuildOutputPanel:
		"""Construct the build log when explicitly requested."""
		return self.dock_host.ensure_panel('build_output')

	@property
	def git_panel(self) -> tyx.ui.git_dialog.GitPanel:
		"""Construct the Git controls when explicitly requested."""
		return self.dock_host.ensure_panel('git')

	@property
	def git_history(self) -> tyx.ui.git_history.HistoryPanel:
		"""Construct the history browser when explicitly requested."""
		return self.dock_host.ensure_panel('git_history')

	def show_find(self) -> str:
		"""Show the find.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.document.read_only:return 'break'
		self.find_panel.open()
		return 'break'

	def show_build_output(self) -> None:
		"""Show the build output."""
		panel=self.dock_host.panels.get('build_output')
		visible=panel is not None and panel.position!='hidden'
		self.show_panel('build_output')
		if visible:self.update_build_output()


	def show_preferences(self,page: str | None=None) -> tyx.ui.dialogs.preferences.PreferencesDialog:
		"""Show the preferences.

		Parameters
		----------
		page : str | None, optional
			Page number or page object to display or inspect.

		Returns
		-------
		tyx.ui.dialogs.preferences.PreferencesDialog
			Value produced by the requested operation.
		"""
		from tyx.ui.dialogs.preferences import PreferencesDialog
		return PreferencesDialog(self,page)

	def save_docks(self) -> None:
		"""Save the docks."""
		try:
			sizes,geometry=self.dock_host.snapshot()
			self.preferences.update(workspace=replace(self.preferences.snapshot().workspace, docks={name: panel.position for name, panel in self.dock_host.entries().items()}, dock_edges={name: panel.last_edge for name, panel in self.dock_host.entries().items()}, dock_sizes=sizes, dock_geometry=geometry, view_layout=self.workspace.panel_layout(), dock_order=self.dock_host.order.copy()))
		except (OSError,ValueError) as error: self.status.set(f'Could not save panel positions: {error}')


	def show_about(self) -> None:
		"""Show the about."""
		from tyx.ui.dialogs.about import AboutDialog
		return AboutDialog(self).show()

	def help(self) -> tyx.ui.dialogs.help.MarkdownWindow:
		"""Return the help for the application.

		Returns
		-------
		tyx.ui.dialogs.help.MarkdownWindow
			The help for the application.
		"""
		from tyx.ui.dialogs.help import MarkdownWindow
		return MarkdownWindow(self)

	def install_application(self) -> None:
		"""Install the application."""
		from tyx.ui.dialogs.install import InstallDialog
		try:dialog=InstallDialog(self)
		except (OSError,ValueError) as error:
			messagebox.showerror('Install TyX',str(error),parent=self);return
		return dialog.show()

	def uninstall_application(self) -> None:
		"""Uninstall the application."""
		from tyx.ui.dialogs.install import UninstallDialog
		try:dialog=UninstallDialog(self)
		except (OSError,ValueError) as error:
			messagebox.showerror('Uninstall TyX',str(error),parent=self);return
		dialog.show()

	def show_reading_level(self) -> None:
		"""Compute reading metrics for the active document's literal prose.

		Returns
		-------
		None
			The report returns after its modal window closes.
		"""
		from tyx.ui.dialogs.readability import ReadingLevelDialog
		return ReadingLevelDialog(self).show()

	def show_statistics(self) -> None:
		"""Show the statistics."""
		from tyx.ui.dialogs.statistics import StatisticsDialog
		return StatisticsDialog(self).show()

	def close(self) -> None:
		"""Close the application and release its resources."""
		for owner in list(self.tabs):
			if owner.session.archive is None and not self.confirm_document(owner):return
		for project in list(self.files.archives.projects.values()):
			if not self.files.archives.confirm_project(project):return
		self.destroy()

	def destroy(self) -> None:
		"""Destroy the application and release its resources."""
		if getattr(self, '_closing', False): return
		if hasattr(self,'toolbar_dock'):self.toolbar_dock.close()
		if hasattr(self,'dock_host'):self.save_docks()
		self._closing = True
		if hasattr(self,'file_drops'):self.file_drops.close()
		self.workspace_controller.close()
		self.git_status.close()
		if hasattr(self, 'selection_status'):self.selection_status.close()
		if hasattr(self, 'files'):self.files.close()
		self.native_window.close()
		if hasattr(self,'global_menu'):self.global_menu.close()
		if self.kde_theme is not None:self.kde_theme.close()
		self.theme_surfaces.close()
		if hasattr(self,'_menu_session'):self._menu_session.destroy()
		# Cancel queued spelling work before waiting for the worker to close.
		for session in self.render_sessions():
			if isinstance(session.editor,WritingText): session.editor.spelling.close()
		for tab in self.tabs:
			if tab.session.backend is not None:tab.session.backend.close()
		self.previews.close()
		self.shared_images.clear()
		if hasattr(self,'files'):self.files.archives.close()
		for tab in self.tabs:
			for view in tab.views:
				if view.reference_ready_timer is not None:self.after_cancel(view.reference_ready_timer);view.reference_ready_timer=None
		self.references.close()
		for timer in self.reveal_timers: self.after_cancel(timer)
		self.reveal_timers.clear()
		for name in ('poll_id','zoom_timer','render_queue_timer'):
			if getattr(self,name,None) is not None: self.after_cancel(getattr(self,name))
		self.builds.close()
		if self.spell_service is not None:self.spell_service.close()
		if self._spelling_future is not None:
			def dispose(future: Future) -> None:
				"""Release a service discovered after application shutdown."""
				if not future.cancelled() and future.exception() is None:future.result().close()
			self._spelling_future.add_done_callback(dispose)
			self._spelling_future.cancel()
			self._spelling_future=None
		super().destroy()
		self.photos.clear(); self.rendered_results.clear()
		self.toolbar_icons.clear(); self.application_icons.clear()
		for name in ('beos_theme_images','beos_theme_recipe','irixium_theme_images','classic_theme_images'):
			getattr(self,name,{}).clear()
		if self.kde_theme is not None:self.kde_theme.status = None; self.kde_theme.ui_font = None
		for tab in self.tabs:
			tab.fonts.clear();tab.identity_photo=None
			for view in tab.views:view.source_mode=None;view.status=None
		self.status = self.toolbar_display = self.toolbar_visible = self.toolbar_location_locked = self.zoom_value = self.zoom_text = None
		self.root_application = None


def main() -> None:
	"""Run the app entry point."""
	from tyx.application.cli import main as launch
	return launch()


if __name__ == "__main__":
	main()
