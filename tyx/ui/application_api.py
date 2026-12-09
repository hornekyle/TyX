"""Delegate application commands to their owning controllers."""
from __future__ import annotations
from tyx.ui.editor.editing import EditorController
from tyx.ui.preview.binding import PreviewBinding
from typing import Callable, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.preview.contracts import PreviewView
	from tyx.ui.components.blocks import InlineFigure, InlineCommand
	from tyx.ui.editor.gutter import LineNumbers
	from tyx.services.rendering import Request
	from tyx.services.rendering import Result
	from tyx.core.source_types import Span
	from tyx.core.source_types import Target
	import pathlib
	import types
	import tyx.ui.components.body_preview
	import tyx.ui.components.fragments
	import tyx.ui.panels.docking
	import tyx.ui.controllers.external_files
	import tyx.ui.components.folded
	import tyx.ui.dialogs.help
	import tyx.ui.menus
	import tyx.ui.dialogs.preferences
	import tyx.core.project
	import tyx.services.rendering
	import tyx.application.startup
	import tyx.core.syntax


from pathlib import Path
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk

from tyx.core.document import Document
from tyx.ui.editor.text import WritingText
from tyx.services.rendering import Renderer
from tyx.ui.workspace.view import DocumentTab
from tyx.ui.panels.navigation import NavigationPanel
from tyx.core.project import ProjectIndex
from tyx.services.build import BuildRunner
from tyx.ui.editor.editing import ComponentController
from tyx.ui.preview.binding import PreviewBinding
from tyx.ui.components.equation import InlineEquation


class ApplicationAPI:
	"""Typed compatibility facade delegating commands to owned subsystems."""

	@property
	def renderer(self) -> Renderer:
		"""Return the renderer for the application api.

		Returns
		-------
		Renderer
			The renderer for the application api.
		"""
		return self.previews.renderer

	@renderer.setter
	def renderer(self, value: Renderer) -> None:
		"""Set the renderer on the owning view or controller.

		Parameters
		----------
		value : Renderer
			Value to validate, assign or convert.
		"""
		self.previews.renderer = value

	@property
	def photos(self) -> dict[tuple[str, int, bytes], ImageTk.PhotoImage]:
		"""Return the photos for the application api.

		Returns
		-------
		dict[tuple[str, int, bytes], ImageTk.PhotoImage]
			The photos for the application api.
		"""
		return self.previews.photos

	@photos.setter
	def photos(self, value: dict[tuple[str, int, bytes], ImageTk.PhotoImage]) -> None:
		"""Set the photos on the owning view or controller.

		Parameters
		----------
		value : dict[tuple[str, int, bytes], ImageTk.PhotoImage]
			Value to validate, assign or convert.
		"""
		self.previews.photos = value

	@property
	def rendered_results(self) -> dict[str, Result]:
		"""Return the rendered results for the application api.

		Returns
		-------
		dict[str, Result]
			The rendered results for the application api.
		"""
		return self.previews.results

	@rendered_results.setter
	def rendered_results(self, value: dict[str, Result]) -> None:
		"""Set the rendered results on the owning view or controller.

		Parameters
		----------
		value : dict[str, Result]
			Value to validate, assign or convert.
		"""
		self.previews.results = value

	@property
	def render_queue_timer(self) -> str | None:
		"""Render the queue timer.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		return self.previews.queue_timer

	@render_queue_timer.setter
	def render_queue_timer(self, value: str | None) -> None:
		"""Set the render queue timer on the owning view or controller.

		Parameters
		----------
		value : str | None
			Value to validate, assign or convert.
		"""
		self.previews.queue_timer = value

	@property
	def builder(self) -> BuildRunner:
		"""Return the builder for the application api.

		Returns
		-------
		BuildRunner
			The builder for the application api.
		"""
		return self.builds.runner

	@builder.setter
	def builder(self, value: BuildRunner) -> None:
		"""Set the builder on the owning view or controller.

		Parameters
		----------
		value : BuildRunner
			Value to validate, assign or convert.
		"""
		self.builds.runner = value

	@property
	def build_output(self) -> str:
		"""Build the output.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.builds.output

	@build_output.setter
	def build_output(self, value: str) -> None:
		"""Set the build output on the owning view or controller.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.
		"""
		self.builds.output = value

	@property
	def project(self) -> ProjectIndex:
		"""Project the application api.

		Returns
		-------
		ProjectIndex
			Value produced by the requested operation.
		"""
		return self.references.project

	@project.setter
	def project(self, value: ProjectIndex) -> None:
		"""Set the project on the owning view or controller.

		Parameters
		----------
		value : ProjectIndex
			Value to validate, assign or convert.
		"""
		self.references.project = value

	@property
	def project_documents(self) -> list[Document]:
		"""Project the documents.

		Returns
		-------
		list[Document]
			Collected values in the order and structure defined by this
			operation.
		"""
		return self.references.documents

	@project_documents.setter
	def project_documents(self, value: list[Document]) -> None:
		"""Set the project documents on the owning view or controller.

		Parameters
		----------
		value : list[Document]
			Value to validate, assign or convert.
		"""
		self.references.documents = value

	@property
	def project_issues(self) -> list[str]:
		"""Project the issues.

		Returns
		-------
		list[str]
			Collected values in the order and structure defined by this
			operation.
		"""
		return self.references.issues

	@project_issues.setter
	def project_issues(self, value: list[str]) -> None:
		"""Set the project issues on the owning view or controller.

		Parameters
		----------
		value : list[str]
			Value to validate, assign or convert.
		"""
		self.references.issues = value

	@property
	def navigation_token(self) -> int:
		"""Return the navigation token for the application api.

		Returns
		-------
		int
			The navigation token for the application api.
		"""
		return self.references.token

	@navigation_token.setter
	def navigation_token(self, value: int) -> None:
		"""Set the navigation token on the owning view or controller.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		"""
		self.references.token = value

	@property
	def navigation_timers(self) -> set[str]:
		"""Return the navigation timers for the application api.

		Returns
		-------
		set[str]
			The navigation timers for the application api.
		"""
		return self.references.timers

	@navigation_timers.setter
	def navigation_timers(self, value: set[str]) -> None:
		"""Set the navigation timers on the owning view or controller.

		Parameters
		----------
		value : set[str]
			Value to validate, assign or convert.
		"""
		self.references.timers = value

	@property
	def next_document_identity(self) -> int:
		"""Return the next document identity for the application api.

		Returns
		-------
		int
			The next document identity for the application api.
		"""
		return self.workspace_controller.model.next_identity

	@next_document_identity.setter
	def next_document_identity(self, value: int) -> None:
		"""Set the next document identity on the owning view or controller.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		"""
		self.workspace_controller.model.next_identity = value

	@property
	def zoom_timer(self) -> str | None:
		"""Return the zoom timer for the application api.

		Returns
		-------
		str | None
			The zoom timer for the application api.
		"""
		return self.appearance.timer

	@zoom_timer.setter
	def zoom_timer(self, value: str | None) -> None:
		"""Set the zoom timer on the owning view or controller.

		Parameters
		----------
		value : str | None
			Value to validate, assign or convert.
		"""
		self.appearance.timer = value

	@property
	def zoom_wheel_remainder(self) -> float:
		"""Return the zoom wheel remainder for the application api.

		Returns
		-------
		float
			The zoom wheel remainder for the application api.
		"""
		return self.appearance.wheel_remainder

	@zoom_wheel_remainder.setter
	def zoom_wheel_remainder(self, value: float) -> None:
		"""Set the zoom wheel remainder on the owning view or controller.

		Parameters
		----------
		value : float
			Value to validate, assign or convert.
		"""
		self.appearance.wheel_remainder = value

	@property
	def tabs(self) -> list[DocumentTab]:
		"""Return the tabs for the application api.

		Returns
		-------
		list[DocumentTab]
			The tabs for the application api.
		"""
		return [session.primary_view for session in self.workspace_controller.model.documents]

	@property
	def active_tab(self) -> DocumentTab:
		"""Return the active tab for the application api.

		Returns
		-------
		DocumentTab
			The active tab for the application api.
		"""
		session = self.workspace_controller.model.active_document
		if session is None: raise AttributeError('No active document.')
		return session.primary_view

	@active_tab.setter
	def active_tab(self, view: DocumentTab) -> None:
		"""Set the active tab on the owning view or controller.

		Parameters
		----------
		view : DocumentTab
			View displaying the document or resource.
		"""
		self.workspace_controller.model.active_document = view.session

	@property
	def active_view(self) -> DocumentTab:
		"""Return the active view for the application api.

		Returns
		-------
		DocumentTab
			The active view for the application api.
		"""
		view = self.workspace_controller.model.active_view
		if view is None: raise AttributeError('No active view.')
		return view

	@active_view.setter
	def active_view(self, view: DocumentTab) -> None:
		"""Set the active view on the owning view or controller.

		Parameters
		----------
		view : DocumentTab
			View displaying the document or resource.
		"""
		self.workspace_controller.model.active_view = view

	@property
	def external_files(self) -> tyx.ui.controllers.external_files.ExternalFiles:
		"""Return the external files for the application api.

		Returns
		-------
		tyx.ui.controllers.external_files.ExternalFiles
			The external files for the application api.
		"""
		if self.files.observer is None: raise AttributeError('File observation has not started.')
		return self.files.observer

	@property
	def document(self) -> Document:
		"""Return the document for the application api.

		Returns
		-------
		Document
			The document for the application api.
		"""
		return self.active_tab.document

	@document.setter
	def document(self, value: Document) -> None:
		"""Set the document on the owning view or controller.

		Parameters
		----------
		value : Document
			Value to validate, assign or convert.
		"""
		self.active_tab.document = value

	@property
	def editor(self) -> WritingText:
		"""Return the editor for the application api.

		Returns
		-------
		WritingText
			The editor for the application api.
		"""
		return self.active_view.editor

	@editor.setter
	def editor(self, value: WritingText) -> None:
		"""Set the editor on the owning view or controller.

		Parameters
		----------
		value : WritingText
			Value to validate, assign or convert.
		"""
		self.active_view.editor = value

	@property
	def gutter(self) -> LineNumbers:
		"""Return the gutter for the application api.

		Returns
		-------
		LineNumbers
			The gutter for the application api.
		"""
		return self.active_view.gutter

	@gutter.setter
	def gutter(self, value: LineNumbers) -> None:
		"""Set the gutter on the owning view or controller.

		Parameters
		----------
		value : LineNumbers
			Value to validate, assign or convert.
		"""
		self.active_view.gutter = value

	@property
	def draft(self) -> InlineEquation | InlineFigure | InlineCommand | None:
		"""Return the draft for the application api.

		Returns
		-------
		InlineEquation | InlineFigure | InlineCommand | None
			The draft for the application api.
		"""
		return self.active_view.draft

	@draft.setter
	def draft(self, value: InlineEquation | InlineFigure | InlineCommand | None) -> None:
		"""Set the draft on the owning view or controller.

		Parameters
		----------
		value : InlineEquation | InlineFigure | InlineCommand | None
			Value to validate, assign or convert.
		"""
		self.active_view.draft = value

	@property
	def editing_span(self) -> Span | None:
		"""Return the editing span for the application api.

		Returns
		-------
		Span | None
			The editing span for the application api.
		"""
		return self.active_view.editing_span

	@editing_span.setter
	def editing_span(self, value: Span | None) -> None:
		"""Set the editing span on the owning view or controller.

		Parameters
		----------
		value : Span | None
			Value to validate, assign or convert.
		"""
		self.active_view.editing_span = value

	@property
	def preview_bindings(self) -> list[PreviewBinding]:
		"""Preview the bindings.

		Returns
		-------
		list[PreviewBinding]
			Collected values in the order and structure defined by this
			operation.
		"""
		return self.active_view.preview_bindings

	@preview_bindings.setter
	def preview_bindings(self, value: list[PreviewBinding]) -> None:
		"""Set the preview bindings on the owning view or controller.

		Parameters
		----------
		value : list[PreviewBinding]
			Value to validate, assign or convert.
		"""
		self.active_view.preview_bindings = value

	@property
	def requests(self) -> list[Request]:
		"""Return the requests for the application api.

		Returns
		-------
		list[Request]
			The requests for the application api.
		"""
		return self.active_view.requests

	@requests.setter
	def requests(self, value: list[Request]) -> None:
		"""Set the requests on the owning view or controller.

		Parameters
		----------
		value : list[Request]
			Value to validate, assign or convert.
		"""
		self.active_view.requests = value

	@property
	def source_mode(self) -> tk.BooleanVar:
		"""Return the source mode for the application api.

		Returns
		-------
		tk.BooleanVar
			The source mode for the application api.
		"""
		return self.active_view.source_mode

	@source_mode.setter
	def source_mode(self, value: tk.BooleanVar) -> None:
		"""Set the source mode on the owning view or controller.

		Parameters
		----------
		value : tk.BooleanVar
			Value to validate, assign or convert.
		"""
		self.active_view.source_mode = value

	@property
	def loading_document(self) -> bool:
		"""Return the loading document for the application api.

		Returns
		-------
		bool
			The loading document for the application api.
		"""
		return self.active_view.loading_document

	@loading_document.setter
	def loading_document(self, value: bool) -> None:
		"""Set the loading document on the owning view or controller.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		self.active_view.loading_document = value

	@property
	def references_ready(self) -> bool:
		"""Return the references ready for the application api.

		Returns
		-------
		bool
			The references ready for the application api.
		"""
		return self.active_view.references_ready

	@references_ready.setter
	def references_ready(self, value: bool) -> None:
		"""Set the references ready on the owning view or controller.

		Parameters
		----------
		value : bool
			Value to validate, assign or convert.
		"""
		self.active_view.references_ready = value

	@property
	def reference_ready_timer(self) -> str | None:
		"""Return the reference ready timer for the application api.

		Returns
		-------
		str | None
			The reference ready timer for the application api.
		"""
		return self.active_view.reference_ready_timer

	@reference_ready_timer.setter
	def reference_ready_timer(self, value: str | None) -> None:
		"""Set the reference ready timer on the owning view or controller.

		Parameters
		----------
		value : str | None
			Value to validate, assign or convert.
		"""
		self.active_view.reference_ready_timer = value

	@property
	def editing(self) -> EditorController:
		"""Return the editing for the application api.

		Returns
		-------
		EditorController
			The editing for the application api.
		"""
		return self.active_view.editing

	@property
	def document_tab(self) -> DocumentTab:
		"""Return the document tab for the application api.

		Returns
		-------
		DocumentTab
			The document tab for the application api.
		"""
		return self.active_view

	@property
	def root_path(self) -> str:
		"""Return the root path for the application api.

		Returns
		-------
		str
			The root path for the application api.
		"""
		return self.active_tab.root_path

	def detect_themes(self) -> list[str]:
		"""Detect the themes.

		Returns
		-------
		list[str]
			Collected values in the order and structure defined by this
			operation.
		"""
		return self.appearance.detect_themes()

	def setup_menu(self) -> None:
		"""Return the setup menu for the application api."""
		return self.layout_builder.setup_menu()

	def refresh_recent_menu(self) -> None:
		"""Refresh the recent menu."""
		return self.files.refresh_recent_menu()

	def store_recent_files(self, files: list[str]) -> None:
		"""Store the recent files.

		Parameters
		----------
		files : list[str]
			Files used by this operation.
		"""
		return self.files.store_recent_files(files)

	def remember_file(self, path: str | Path | None) -> None:
		"""Remember the file.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.
		"""
		return self.files.remember_file(path)

	def clear_recent_files(self) -> None:
		"""Clear the recent files."""
		return self.files.clear_recent_files()

	def setup_widgets(self) -> None:
		"""Return the setup widgets for the application api."""
		return self.layout_builder.setup_widgets()

	def document_changed(self, tab: DocumentTab, cursor: int=0, *, preserve_cursor_positions: bool=False) -> None:
		"""Handle changes to the document.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		cursor : int, optional
			Parser position or token cursor used to read source.
		preserve_cursor_positions : bool, optional
			Whether to enable preserve cursor positions for this operation.
		"""
		return self.workspace_controller.document_changed(tab, cursor, preserve_cursor_positions=preserve_cursor_positions)

	def update_tab_bar(self) -> None:
		"""Update the tab bar."""
		return self.workspace_controller.update_tab_bar()

	def update_tab_titles(self) -> None:
		"""Update the tab titles."""
		return self.workspace_controller.update_tab_titles()

	def references_available(self) -> bool:
		"""Return the references available for the application api.

		Returns
		-------
		bool
			The references available for the application api.
		"""
		return self.references.references_available()

	def guard_reference_event(self, event: tk.Event | None=None) -> str | None:
		"""Return the guard reference event for the application api.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The guard reference event for the application api.
		"""
		return self.references.guard_reference_event(event)

	def set_reference_controls(self, ready: bool) -> None:
		"""Set the reference controls.

		Parameters
		----------
		ready : bool
			Whether to enable ready for this operation.
		"""
		return self.references.set_reference_controls(ready)

	def begin_reference_loading(self) -> None:
		"""Begin the reference loading."""
		return self.references.begin_reference_loading()

	def update_reference_access(self) -> None:
		"""Update the reference access."""
		return self.references.update_reference_access()

	def finish_reference_loading(self) -> None:
		"""Finish the reference loading."""
		return self.references.finish_reference_loading()

	def shift_navigation(self, document: Document) -> None:
		"""Shift navigation source positions after an edit.

		Parameters
		----------
		document : Document
			Source document or shared document model.
		"""
		return self.references.shift_navigation(document)

	def refresh_index(self) -> None:
		"""Refresh the index."""
		return self.references.refresh_index()

	def navigate_location(self, location: tyx.core.project.Location) -> None:
		"""Navigate the location.

		Parameters
		----------
		location : tyx.core.project.Location
			Location used by this operation.
		"""
		return self.references.navigate_location(location)

	def schedule_navigation(self, callback: Callable[[], None], delay: int=0) -> None:
		"""Schedule the navigation.

		Parameters
		----------
		callback : Callable[[], None]
			Callable invoked when the operation produces its result.
		delay : int, optional
			Delay before the deferred operation is attempted.
		"""
		return self.references.schedule_navigation(callback, delay)

	def goto_selected(self, event: tk.Event | None=None) -> str:
		"""Return the goto selected for the application api.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The goto selected for the application api.
		"""
		return self.references.goto_selected(event)

	def schedule_rendering(self) -> None:
		"""Schedule the rendering."""
		return self.previews.schedule_rendering()

	def queue_rendering(self, extra: Iterable[Request]=()) -> None:
		"""Queue the rendering.

		Parameters
		----------
		extra : Iterable[Request], optional
			Extra used by this operation.
		"""
		return self.previews.queue_rendering(extra)

	def render_result(self, key: str) -> Result | None:
		"""Render the result.

		Parameters
		----------
		key : str
			Key identifying the requested item or cached result.

		Returns
		-------
		Result | None
			Result of the operation, or None when no value is available.
		"""
		return self.previews.render_result(key)

	def photo(self, result: tyx.services.rendering.Result, tab: PreviewView | None=None) -> ImageTk.PhotoImage:
		"""Return the photo for the application api.

		Parameters
		----------
		result : tyx.services.rendering.Result
			Completed result to inspect, retain or display.
		tab : PreviewView | None, optional
			Document tab affected by the operation.

		Returns
		-------
		ImageTk.PhotoImage
			The photo for the application api.
		"""
		return self.previews.photo(result, tab)

	def clear_equation_preview(self, widget: tk.Widget, message: str) -> None:
		"""Clear the equation preview.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		message : str
			User-facing or diagnostic message for the operation.
		"""
		return self.previews.clear_equation_preview(widget,message)

	def adopt_equation_preview(self, widget: tk.Widget, request: Request, tab: PreviewView, bindings: Iterable[PreviewBinding]) -> Result | None:
		"""Return the adopt equation preview for the application api.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		request : Request
			Request describing the work or resource to process.
		tab : PreviewView
			Document tab affected by the operation.
		bindings : Iterable[PreviewBinding]
			Bindings used by this operation.

		Returns
		-------
		Result | None
			The adopt equation preview for the application api.
		"""
		return self.previews.adopt_equation_preview(widget,request,tab,bindings)

	def show_equation_result(self, widget: tk.Widget, result: Result, tab: PreviewView, *, draft: bool=False) -> None:
		"""Show the equation result.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		result : Result
			Completed result to inspect, retain or display.
		tab : PreviewView
			Document tab affected by the operation.
		draft : bool, optional
			Whether to enable draft for this operation.
		"""
		return self.previews.show_equation_result(widget, result, tab, draft=draft)

	def retain_render_results(self, sessions: Iterable[ComponentController]) -> None:
		"""Retain the render results.

		Parameters
		----------
		sessions : Iterable[ComponentController]
			Sessions used by this operation.
		"""
		return self.previews.retain_render_results(sessions)

	def refresh_images(self) -> None:
		"""Refresh the images."""
		if self.active_view.refresh_view():return
		return self.previews.refresh_images()

	def refresh_figure_previews(self) -> None:
		"""Refresh the figure previews."""
		return self.previews.refresh_figure_previews()

	def toggle_toolbar(self, persist: bool=True) -> None:
		"""Toggle the toolbar.

		Parameters
		----------
		persist : bool, optional
			Whether to save the changed values in user preferences.
		"""
		return self.appearance.toggle_toolbar(persist)

	def configure_toolbar(self, persist: bool=True) -> None:
		"""Configure the toolbar.

		Parameters
		----------
		persist : bool, optional
			Whether to save the changed values in user preferences.
		"""
		return self.appearance.configure_toolbar(persist)

	def style_toolbar_buttons(self, buttons: dict[str, ttk.Button | ttk.Checkbutton]) -> None:
		"""Style the toolbar buttons.

		Parameters
		----------
		buttons : dict[str, ttk.Button | ttk.Checkbutton]
			Buttons used by this operation.
		"""
		return self.appearance.style_toolbar_buttons(buttons)

	def choose_editor_background(self) -> None:
		"""Choose the editor background."""
		return self.appearance.choose_editor_background()

	def configure_inline_commands(self) -> tyx.ui.dialogs.preferences.PreferencesDialog:
		"""Configure the inline commands.

		Returns
		-------
		tyx.ui.dialogs.preferences.PreferencesDialog
			Value produced by the requested operation.
		"""
		return self.appearance.configure_inline_commands()

	def set_inline_commands(self, names: list[str]) -> None:
		"""Set the inline commands.

		Parameters
		----------
		names : list[str]
			Names used by this operation.
		"""
		return self.appearance.set_inline_commands(names)

	def apply_editor_indentation(self) -> None:
		"""Apply the editor indentation."""
		return self.appearance.apply_editor_indentation()

	def apply_editor_fonts(self) -> None:
		"""Apply the editor fonts."""
		return self.appearance.apply_editor_fonts()

	def refresh_session_fonts(self, session: ComponentController) -> None:
		"""Refresh the session fonts.

		Parameters
		----------
		session : ComponentController
			Shared document or editing session for this operation.
		"""
		return self.appearance.refresh_session_fonts(session)

	def apply_editor_colors(self, colors: dict[str, str]) -> None:
		"""Apply the editor colors.

		Parameters
		----------
		colors : dict[str, str]
			Editor palette mapping display roles to color values.
		"""
		return self.appearance.apply_editor_colors(colors)

	def refresh_equation_previews(self) -> None:
		"""Refresh the equation previews."""
		return self.previews.refresh_equation_previews()

	def configure_editor_background(self, color: str) -> None:
		"""Configure the editor background.

		Parameters
		----------
		color : str
			Color assigned to the requested display role.
		"""
		return self.appearance.configure_editor_background(color)

	def ensure_label(self, target: Target) -> str | None:
		"""Ensure the label.

		Parameters
		----------
		target : Target
			Destination or indexed target for the operation.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		return self.references.ensure_label(target)

	def label_selected(self, panel: NavigationPanel | None=None) -> None:
		"""Navigate to the selected label or reference target.

		Parameters
		----------
		panel : NavigationPanel | None, optional
			Dockable panel to update or inspect.
		"""
		return self.references.label_selected(panel)

	def pick_reference(self) -> str:
		"""Return the pick reference for the application api.

		Returns
		-------
		str
			The pick reference for the application api.
		"""
		if self.document.read_only or not self.active_view.supports_references:return 'break'
		return self.references.pick_reference()

	def active_session(self) -> tyx.ui.components.fragments.FragmentSession | DocumentTab:
		"""Return the active session for the application api.

		Returns
		-------
		tyx.ui.components.fragments.FragmentSession | DocumentTab
			The active session for the application api.
		"""
		return self.workspace_controller.active_session()

	def confirm_discard(self) -> bool:
		"""Return the confirm discard for the application api.

		Returns
		-------
		bool
			The confirm discard for the application api.
		"""
		return self.files.confirm_discard()

	def confirm_document(self, owner: DocumentTab) -> bool:
		"""Return the confirm document for the application api.

		Parameters
		----------
		owner : DocumentTab
			Object whose resource use is registered or being updated.

		Returns
		-------
		bool
			The confirm document for the application api.
		"""
		return self.files.confirm_document(owner)

	def activate_tab(self, tab: DocumentTab, view: DocumentTab | None=None, *, refresh_navigation: bool=True) -> None:
		"""Activate the tab.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		view : DocumentTab | None, optional
			View displaying the document or resource.
		refresh_navigation : bool, optional
			Whether to enable refresh navigation for this operation.
		"""
		return self.workspace_controller.activate_tab(tab, view, refresh_navigation=refresh_navigation)

	def select_tab(self, event: tk.Event | None=None) -> None:
		"""Select the tab.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		return self.workspace_controller.select_tab(event)

	def click_tab_close(self, event: tk.Event) -> str | None:
		"""Return the click tab close for the application api.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The click tab close for the application api.
		"""
		return self.workspace_controller.click_tab_close(event)

	def middle_close_tab(self, event: tk.Event) -> None:
		"""Close the document tab selected with the middle mouse button.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		return self.workspace_controller.middle_close_tab(event)

	def new(self) -> str:
		"""Create the application api.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.workspace_controller.new()

	def open(self) -> str:
		"""Open the application api.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.files.open()

	def open_path(self, path: str | Path | None, project_entry: pathlib.Path | None=None, document: Document | None=None) -> DocumentTab | None:
		"""Open the path.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.
		project_entry : pathlib.Path | None, optional
			Project entry used by this operation.
		document : Document | None, optional
			Source document or shared document model.

		Returns
		-------
		DocumentTab | None
			Result of the operation, or None when no value is available.
		"""
		return self.files.open_path(path, project_entry, document)

	def set_external_change(self, tab: DocumentTab, snapshot: tyx.ui.controllers.external_files.DiskSnapshot | None) -> None:
		"""Set the external change.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot | None
			Captured immutable state to read, compare or restore.
		"""
		return self.files.set_external_change(tab, snapshot)

	def external_file_changed(self, snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
		"""Handle changes to the external file.

		Parameters
		----------
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot
			Captured immutable state to read, compare or restore.
		"""
		return self.files.external_file_changed(snapshot)

	def can_review_disk(self, tab: DocumentTab) -> bool:
		"""Report whether the current state allows review disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.

		Returns
		-------
		bool
			Whether the current state allows review disk.
		"""
		return self.files.can_review_disk(tab)

	def apply_disk_version(self, tab: DocumentTab, snapshot: tyx.ui.controllers.external_files.DiskSnapshot, text: str | None=None) -> None:
		"""Apply the disk version.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		snapshot : tyx.ui.controllers.external_files.DiskSnapshot
			Captured immutable state to read, compare or restore.
		text : str | None, optional
			Text to inspect, display or transform.
		"""
		return self.files.apply_disk_version(tab, snapshot, text)

	def review_disk(self, tab: DocumentTab) -> None:
		"""Review the disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		return self.files.review_disk(tab)

	def reload_disk(self, tab: DocumentTab) -> None:
		"""Reload the disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		return self.files.reload_disk(tab)

	def recreate_disk(self, tab: DocumentTab) -> None:
		"""Recreate the disk.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		return self.files.recreate_disk(tab)

	def load_path(self, path: str | Path | None) -> DocumentTab | None:
		"""Load the path.

		Parameters
		----------
		path : str | Path | None
			Filesystem path of the file or directory being processed.

		Returns
		-------
		DocumentTab | None
			Result of the operation, or None when no value is available.
		"""
		return self.files.load_path(path)

	def close_tab(self) -> str:
		"""Close the tab.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.workspace_controller.close_tab()

	def save_all(self) -> bool:
		"""Save the all.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.files.save_all()

	def save_document(self, owner: DocumentTab) -> bool:
		"""Save the document.

		Parameters
		----------
		owner : DocumentTab
			Object whose resource use is registered or being updated.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.files.save_document(owner)

	def save(self) -> bool:
		"""Save the application api.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.files.save()

	def save_as(self) -> bool:
		"""Save the as.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.files.save_as()

	def save_to(self, path: str | Path | None) -> bool:
		"""Save the to.

		Parameters
		----------
		path : str | Path | None
			Destination path for the generated or saved file.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.files.save_to(path)

	def save_tab_to(self, owner: DocumentTab, path: str | Path | None) -> bool:
		"""Save the tab to.

		Parameters
		----------
		owner : DocumentTab
			Object whose resource use is registered or being updated.
		path : str | Path | None
			Destination path for the generated or saved file.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return self.files.save_tab_to(owner, path)

	def build_document(self) -> None:
		"""Build the document."""
		if not self.builds.can_build(self.active_view):return
		return self.builds.build_document()

	def navigation_panels(self) -> list[NavigationPanel]:
		"""Return the navigation panels for the application api.

		Returns
		-------
		list[NavigationPanel]
			The navigation panels for the application api.
		"""
		return self.references.navigation_panels()

	def update_build_output(self) -> None:
		"""Update the build output."""
		return self.builds.update_build_output()

	def queue_zoom(self, value: float | str) -> None:
		"""Queue the zoom.

		Parameters
		----------
		value : float | str
			Value to validate, assign or convert.
		"""
		return self.appearance.queue_zoom(value)

	def set_zoom(self, value: int) -> None:
		"""Set the zoom.

		Parameters
		----------
		value : int
			Value to validate, assign or convert.
		"""
		return self.appearance.set_zoom(value)

	def poll_zoom_images(self, tab: DocumentTab) -> None:
		"""Poll the zoom images.

		Parameters
		----------
		tab : DocumentTab
			Document tab affected by the operation.
		"""
		return self.appearance.poll_zoom_images(tab)

	def adjust_zoom_from_wheel(self, event: types.SimpleNamespace, forced_units: int | None=None) -> str:
		"""Return the adjust zoom from wheel for the application api.

		Parameters
		----------
		event : types.SimpleNamespace
			Event that triggered this handler; omitted for a direct call.
		forced_units : int | None, optional
			Forced units used by this operation.

		Returns
		-------
		str
			The adjust zoom from wheel for the application api.
		"""
		return self.appearance.adjust_zoom_from_wheel(event, forced_units)

	def toggle_spelling(self, from_toolbar: bool=False) -> None:
		"""Toggle the spelling.

		Parameters
		----------
		from_toolbar : bool, optional
			Whether to enable from toolbar for this operation.
		"""
		return self.appearance.toggle_spelling(from_toolbar)

	def refresh_spelling(self) -> None:
		"""Refresh the spelling."""
		return self.appearance.refresh_spelling()

