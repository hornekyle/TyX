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
		return self.previews.renderer

	@renderer.setter
	def renderer(self, value: Renderer) -> None:
		self.previews.renderer = value

	@property
	def photos(self) -> dict[tuple[str, int, bytes], ImageTk.PhotoImage]:
		return self.previews.photos

	@photos.setter
	def photos(self, value: dict[tuple[str, int, bytes], ImageTk.PhotoImage]) -> None:
		self.previews.photos = value

	@property
	def rendered_results(self) -> dict[str, Result]:
		return self.previews.results

	@rendered_results.setter
	def rendered_results(self, value: dict[str, Result]) -> None:
		self.previews.results = value

	@property
	def render_queue_timer(self) -> str | None:
		return self.previews.queue_timer

	@render_queue_timer.setter
	def render_queue_timer(self, value: str | None) -> None:
		self.previews.queue_timer = value

	@property
	def builder(self) -> BuildRunner:
		return self.builds.runner

	@builder.setter
	def builder(self, value: BuildRunner) -> None:
		self.builds.runner = value

	@property
	def build_output(self) -> str:
		return self.builds.output

	@build_output.setter
	def build_output(self, value: str) -> None:
		self.builds.output = value

	@property
	def project(self) -> ProjectIndex:
		return self.references.project

	@project.setter
	def project(self, value: ProjectIndex) -> None:
		self.references.project = value

	@property
	def project_documents(self) -> list[Document]:
		return self.references.documents

	@project_documents.setter
	def project_documents(self, value: list[Document]) -> None:
		self.references.documents = value

	@property
	def project_issues(self) -> list[str]:
		return self.references.issues

	@project_issues.setter
	def project_issues(self, value: list[str]) -> None:
		self.references.issues = value

	@property
	def navigation_token(self) -> int:
		return self.references.token

	@navigation_token.setter
	def navigation_token(self, value: int) -> None:
		self.references.token = value

	@property
	def navigation_timers(self) -> set[str]:
		return self.references.timers

	@navigation_timers.setter
	def navigation_timers(self, value: set[str]) -> None:
		self.references.timers = value

	@property
	def next_document_identity(self) -> int:
		return self.workspace_controller.model.next_identity

	@next_document_identity.setter
	def next_document_identity(self, value: int) -> None:
		self.workspace_controller.model.next_identity = value

	@property
	def zoom_timer(self) -> str | None:
		return self.appearance.timer

	@zoom_timer.setter
	def zoom_timer(self, value: str | None) -> None:
		self.appearance.timer = value

	@property
	def zoom_wheel_remainder(self) -> float:
		return self.appearance.wheel_remainder

	@zoom_wheel_remainder.setter
	def zoom_wheel_remainder(self, value: float) -> None:
		self.appearance.wheel_remainder = value

	@property
	def tabs(self) -> list[DocumentTab]:
		return [session.primary_view for session in self.workspace_controller.model.documents]

	@property
	def active_tab(self) -> DocumentTab:
		session = self.workspace_controller.model.active_document
		if session is None: raise AttributeError('No active document.')
		return session.primary_view

	@active_tab.setter
	def active_tab(self, view: DocumentTab) -> None:
		self.workspace_controller.model.active_document = view.session

	@property
	def active_view(self) -> DocumentTab:
		view = self.workspace_controller.model.active_view
		if view is None: raise AttributeError('No active view.')
		return view

	@active_view.setter
	def active_view(self, view: DocumentTab) -> None:
		self.workspace_controller.model.active_view = view

	@property
	def external_files(self) -> tyx.ui.controllers.external_files.ExternalFiles:
		if self.files.observer is None: raise AttributeError('File observation has not started.')
		return self.files.observer

	@property
	def document(self) -> Document:
		return self.active_tab.document

	@document.setter
	def document(self, value: Document) -> None:
		self.active_tab.document = value

	@property
	def editor(self) -> WritingText:
		return self.active_view.editor

	@editor.setter
	def editor(self, value: WritingText) -> None:
		self.active_view.editor = value

	@property
	def gutter(self) -> LineNumbers:
		return self.active_view.gutter

	@gutter.setter
	def gutter(self, value: LineNumbers) -> None:
		self.active_view.gutter = value

	@property
	def draft(self) -> InlineEquation | InlineFigure | InlineCommand | None:
		return self.active_view.draft

	@draft.setter
	def draft(self, value: InlineEquation | InlineFigure | InlineCommand | None) -> None:
		self.active_view.draft = value

	@property
	def editing_span(self) -> Span | None:
		return self.active_view.editing_span

	@editing_span.setter
	def editing_span(self, value: Span | None) -> None:
		self.active_view.editing_span = value

	@property
	def preview_bindings(self) -> list[PreviewBinding]:
		return self.active_view.preview_bindings

	@preview_bindings.setter
	def preview_bindings(self, value: list[PreviewBinding]) -> None:
		self.active_view.preview_bindings = value

	@property
	def requests(self) -> list[Request]:
		return self.active_view.requests

	@requests.setter
	def requests(self, value: list[Request]) -> None:
		self.active_view.requests = value

	@property
	def source_mode(self) -> tk.BooleanVar:
		return self.active_view.source_mode

	@source_mode.setter
	def source_mode(self, value: tk.BooleanVar) -> None:
		self.active_view.source_mode = value

	@property
	def loading_document(self) -> bool:
		return self.active_view.loading_document

	@loading_document.setter
	def loading_document(self, value: bool) -> None:
		self.active_view.loading_document = value

	@property
	def references_ready(self) -> bool:
		return self.active_view.references_ready

	@references_ready.setter
	def references_ready(self, value: bool) -> None:
		self.active_view.references_ready = value

	@property
	def reference_ready_timer(self) -> str | None:
		return self.active_view.reference_ready_timer

	@reference_ready_timer.setter
	def reference_ready_timer(self, value: str | None) -> None:
		self.active_view.reference_ready_timer = value

	@property
	def editing(self) -> EditorController:
		return self.active_view.editing

	@property
	def document_tab(self) -> DocumentTab:
		return self.active_view

	@property
	def root_path(self) -> str:
		return self.active_tab.root_path

	def detect_themes(self) -> list[str]:
		return self.appearance.detect_themes()

	def setup_menu(self) -> None:
		return self.layout_builder.setup_menu()

	def refresh_recent_menu(self) -> None:
		return self.files.refresh_recent_menu()

	def store_recent_files(self, files: list[str]) -> None:
		return self.files.store_recent_files(files)

	def remember_file(self, path: str | Path | None) -> None:
		return self.files.remember_file(path)

	def clear_recent_files(self) -> None:
		return self.files.clear_recent_files()

	def setup_widgets(self) -> None:
		return self.layout_builder.setup_widgets()

	def document_changed(self, tab: DocumentTab, cursor: int=0, *, preserve_cursor_positions: bool=False) -> None:
		return self.workspace_controller.document_changed(tab, cursor, preserve_cursor_positions=preserve_cursor_positions)

	def update_tab_bar(self) -> None:
		return self.workspace_controller.update_tab_bar()

	def update_tab_titles(self) -> None:
		return self.workspace_controller.update_tab_titles()

	def references_available(self) -> bool:
		return self.references.references_available()

	def guard_reference_event(self, event: tk.Event | None=None) -> str | None:
		return self.references.guard_reference_event(event)

	def set_reference_controls(self, ready: bool) -> None:
		return self.references.set_reference_controls(ready)

	def begin_reference_loading(self) -> None:
		return self.references.begin_reference_loading()

	def update_reference_access(self) -> None:
		return self.references.update_reference_access()

	def finish_reference_loading(self) -> None:
		return self.references.finish_reference_loading()

	def shift_navigation(self, document: Document) -> None:
		return self.references.shift_navigation(document)

	def refresh_index(self) -> None:
		return self.references.refresh_index()

	def navigate_location(self, location: tyx.core.project.Location) -> None:
		return self.references.navigate_location(location)

	def schedule_navigation(self, callback: Callable[[], None], delay: int=0) -> None:
		return self.references.schedule_navigation(callback, delay)

	def goto_selected(self, event: tk.Event | None=None) -> str:
		return self.references.goto_selected(event)

	def schedule_rendering(self) -> None:
		return self.previews.schedule_rendering()

	def queue_rendering(self, extra: Iterable[Request]=()) -> None:
		return self.previews.queue_rendering(extra)

	def render_result(self, key: str) -> Result | None:
		return self.previews.render_result(key)

	def photo(self, result: tyx.services.rendering.Result, tab: PreviewView | None=None) -> ImageTk.PhotoImage:
		return self.previews.photo(result, tab)

	def clear_equation_preview(self, widget: tk.Widget, message: str) -> None:
		return self.previews.clear_equation_preview(widget,message)

	def adopt_equation_preview(self, widget: tk.Widget, request: Request, tab: PreviewView, bindings: Iterable[PreviewBinding]) -> Result | None:
		return self.previews.adopt_equation_preview(widget,request,tab,bindings)

	def show_equation_result(self, widget: tk.Widget, result: Result, tab: PreviewView, *, draft: bool=False) -> None:
		return self.previews.show_equation_result(widget, result, tab, draft=draft)

	def retain_render_results(self, sessions: Iterable[ComponentController]) -> None:
		return self.previews.retain_render_results(sessions)

	def refresh_images(self) -> None:
		if self.active_view.refresh_view():return
		return self.previews.refresh_images()

	def refresh_figure_previews(self) -> None:
		return self.previews.refresh_figure_previews()

	def toggle_toolbar(self, persist: bool=True) -> None:
		return self.appearance.toggle_toolbar(persist)

	def configure_toolbar(self, persist: bool=True) -> None:
		return self.appearance.configure_toolbar(persist)

	def style_toolbar_buttons(self, buttons: dict[str, ttk.Button | ttk.Checkbutton]) -> None:
		return self.appearance.style_toolbar_buttons(buttons)

	def choose_editor_background(self) -> None:
		return self.appearance.choose_editor_background()

	def configure_inline_commands(self) -> tyx.ui.dialogs.preferences.PreferencesDialog:
		return self.appearance.configure_inline_commands()

	def set_inline_commands(self, names: list[str]) -> None:
		return self.appearance.set_inline_commands(names)

	def apply_editor_indentation(self) -> None:
		return self.appearance.apply_editor_indentation()

	def apply_editor_fonts(self) -> None:
		return self.appearance.apply_editor_fonts()

	def refresh_session_fonts(self, session: ComponentController) -> None:
		return self.appearance.refresh_session_fonts(session)

	def apply_editor_colors(self, colors: dict[str, str]) -> None:
		return self.appearance.apply_editor_colors(colors)

	def refresh_equation_previews(self) -> None:
		return self.previews.refresh_equation_previews()

	def configure_editor_background(self, color: str) -> None:
		return self.appearance.configure_editor_background(color)

	def ensure_label(self, target: Target) -> str | None:
		return self.references.ensure_label(target)

	def label_selected(self, panel: NavigationPanel | None=None) -> None:
		return self.references.label_selected(panel)

	def pick_reference(self) -> str:
		if self.document.read_only or not self.active_view.supports_references:return 'break'
		return self.references.pick_reference()

	def active_session(self) -> tyx.ui.components.fragments.FragmentSession | DocumentTab:
		return self.workspace_controller.active_session()

	def confirm_discard(self) -> bool:
		return self.files.confirm_discard()

	def confirm_document(self, owner: DocumentTab) -> bool:
		return self.files.confirm_document(owner)

	def activate_tab(self, tab: DocumentTab, view: DocumentTab | None=None, *, refresh_navigation: bool=True) -> None:
		return self.workspace_controller.activate_tab(tab, view, refresh_navigation=refresh_navigation)

	def select_tab(self, event: tk.Event | None=None) -> None:
		return self.workspace_controller.select_tab(event)

	def click_tab_close(self, event: tk.Event) -> str | None:
		return self.workspace_controller.click_tab_close(event)

	def middle_close_tab(self, event: tk.Event) -> None:
		return self.workspace_controller.middle_close_tab(event)

	def new(self) -> str:
		return self.workspace_controller.new()

	def open(self) -> str:
		return self.files.open()

	def open_path(self, path: str | Path | None, project_entry: pathlib.Path | None=None, document: Document | None=None) -> DocumentTab | None:
		return self.files.open_path(path, project_entry, document)

	def set_external_change(self, tab: DocumentTab, snapshot: tyx.ui.controllers.external_files.DiskSnapshot | None) -> None:
		return self.files.set_external_change(tab, snapshot)

	def external_file_changed(self, snapshot: tyx.ui.controllers.external_files.DiskSnapshot) -> None:
		return self.files.external_file_changed(snapshot)

	def can_review_disk(self, tab: DocumentTab) -> bool:
		return self.files.can_review_disk(tab)

	def apply_disk_version(self, tab: DocumentTab, snapshot: tyx.ui.controllers.external_files.DiskSnapshot, text: str | None=None) -> None:
		return self.files.apply_disk_version(tab, snapshot, text)

	def review_disk(self, tab: DocumentTab) -> None:
		return self.files.review_disk(tab)

	def reload_disk(self, tab: DocumentTab) -> None:
		return self.files.reload_disk(tab)

	def recreate_disk(self, tab: DocumentTab) -> None:
		return self.files.recreate_disk(tab)

	def load_path(self, path: str | Path | None) -> DocumentTab | None:
		return self.files.load_path(path)

	def close_tab(self) -> str:
		return self.workspace_controller.close_tab()

	def save_all(self) -> bool:
		return self.files.save_all()

	def save_document(self, owner: DocumentTab) -> bool:
		return self.files.save_document(owner)

	def save(self) -> bool:
		return self.files.save()

	def save_as(self) -> bool:
		return self.files.save_as()

	def save_to(self, path: str | Path | None) -> bool:
		return self.files.save_to(path)

	def save_tab_to(self, owner: DocumentTab, path: str | Path | None) -> bool:
		return self.files.save_tab_to(owner, path)

	def build_document(self) -> None:
		if not self.builds.can_build(self.active_view):return
		return self.builds.build_document()

	def navigation_panels(self) -> list[NavigationPanel]:
		return self.references.navigation_panels()

	def update_build_output(self) -> None:
		return self.builds.update_build_output()

	def queue_zoom(self, value: float | str) -> None:
		return self.appearance.queue_zoom(value)

	def set_zoom(self, value: int) -> None:
		return self.appearance.set_zoom(value)

	def poll_zoom_images(self, tab: DocumentTab) -> None:
		return self.appearance.poll_zoom_images(tab)

	def adjust_zoom_from_wheel(self, event: types.SimpleNamespace, forced_units: int | None=None) -> str:
		return self.appearance.adjust_zoom_from_wheel(event, forced_units)

	def toggle_spelling(self, from_toolbar: bool=False) -> None:
		return self.appearance.toggle_spelling(from_toolbar)

	def refresh_spelling(self) -> None:
		return self.appearance.refresh_spelling()

