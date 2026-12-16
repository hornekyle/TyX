"""Schedule previews and retain results and Tk image resources."""
from __future__ import annotations
from typing import Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.preview.contracts import PreviewView
	from tyx.services.rendering import Request
	from tyx.services.rendering import Result
	import tyx.ui.components.body_preview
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


from io import BytesIO
from time import perf_counter
import tkinter as tk

from PIL import Image, ImageTk

from tyx.services.rendering import Renderer
from tyx.core.analysis_cache import AnalysisCache
from tyx.ui.editor.editing import ComponentController
from tyx.ui.components.equation import InlineEquation
from tyx.ui.preview.binding import PreviewBinding


if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.dialogs.color_example import ColorExample

class PreviewController:
	"""Own preview scheduling, pinned results and main-thread Tk images."""

	def __init__(self, app: Application, renderer: Renderer) -> None:
		"""Initialize the preview controller.

		Parameters
		----------
		app : Application
			Application or editor controller that owns the operation.
		renderer : Renderer
			Renderer used by this operation.
		"""
		self.app = app
		self.renderer = renderer
		self.photos: dict[tuple[str, int, bytes], ImageTk.PhotoImage] = {}
		self.results: dict[str, Result] = {}
		self.queue_timer: str | None = None
		self.closed = False
		self.request_cache=AnalysisCache();self.request_cache.MAX_ENTRIES=256
		self.auxiliary_requests: dict[ColorExample,tuple[Request,...]]={}

	def intern_request(self, request: Request) -> Request:
		"""Return the intern request for the preview controller.

		Parameters
		----------
		request : Request
			Request describing the work or resource to process.

		Returns
		-------
		Request
			The intern request for the preview controller.
		"""
		return self.request_cache.get(request,lambda:request,cost=2*(len(request.equation)+len(request.context)+len(request.root)+len(request.project_root)+len(request.source_directory)))

	def schedule_rendering(self) -> None:
		"""Collapse bursts of preview timers/errors into one queue traversal."""
		if getattr(self.app, '_closing', False) or getattr(self.app, 'render_queue_timer', None) is not None:return
		def enqueue() -> None:
			"""Enqueue the schedule rendering."""
			self.queue_timer = None
			if not getattr(self.app, '_closing', False):self.app.queue_rendering()
		self.queue_timer = self.app.after_idle(enqueue)

	def queue_rendering(self, extra: Iterable[Request]=()) -> None:
		"""Queue the rendering.

		Parameters
		----------
		extra : Iterable[Request], optional
			Extra used by this operation.
		"""
		if getattr(self.app, '_closing', False):return
		if getattr(self.app, 'render_queue_timer', None) is not None:
			self.app.after_cancel(self.queue_timer);self.queue_timer = None
		requests = list(extra)
		for auxiliary in self.auxiliary_requests.values():requests.extend(auxiliary)
		for session in self.app.render_sessions():
			requests.extend(binding.request for binding in session.preview_bindings
				if not binding.populated and binding.request is not None)
			if isinstance(session.draft, InlineEquation) and session.draft.preview_request is not None and (session.draft.result is None or session.draft.result.key!=session.draft.key):
				requests.insert(0, session.draft.preview_request)
		if not (requests or self.auxiliary_requests or self.renderer.has_work or self.results or self.photos or self.app.shared_images.expired):return
		self.renderer.request(request for request in requests if request.key not in self.results)
		self.app.request_work_poll()

	def render_result(self,key: str) -> Result | None:
		"""Keep visible previews usable after renderer cache eviction.

			Visible previews remain usable after the renderer's bounded cache evicts
			them.

			Parameters
			----------
			key : str
				Content-derived key identifying a preview request.

			Returns
			-------
			Result or None
				Pinned or cached preview result when one is available.
			"""
		return self.results.get(key) or self.renderer.cache.get(key)

	def photo(self,result: tyx.services.rendering.Result,tab: PreviewView | None=None) -> ImageTk.PhotoImage:
		"""Return the photo for the preview controller.

		Parameters
		----------
		result : tyx.services.rendering.Result
			Completed result to inspect, retain or display.
		tab : PreviewView | None, optional
			Document tab affected by the operation.

		Returns
		-------
		ImageTk.PhotoImage
			The photo for the preview controller.
		"""
		tab = tab or self.app.active_view
		key = result.key,tab.zoom,result.png
		if key not in self.photos:
			with Image.open(BytesIO(result.png)) as original:
				image = original.convert('RGBA')
				self.photos[key] = ImageTk.PhotoImage(image,master=self.app)
		return self.photos[key]

	def clear_equation_preview(self, widget: tk.Widget, message: str) -> None:
		"""Release a preview image and present source-validation guidance.

		Parameters
		----------
		widget : tkinter.Widget
			Preview label whose Tk image ownership is released.
		message : str
			Guidance shown in place of the preview.
		"""
		changed=bool(widget.cget('image')) or widget.cget('text')!=message
		widget._equation_photo=widget._equation_photo_key=None
		widget._equation_image_name=''
		if changed:
			widget.configure(image='',text=message)
			widget.event_generate('<<EquationPreviewChanged>>',when='tail')

	def adopt_equation_preview(self, widget: tk.Widget, request: Request, tab: PreviewView, bindings: Iterable[PreviewBinding]) -> Result | None:
		"""Transfer a matching image through the preview resource owner.

		Parameters
		----------
		widget : tkinter.Widget
			New equation editor preview label.
		request : Request
			Exact rendering identity to reuse.
		tab : PreviewView
			Document presentation owning zoom and fonts.
		bindings : iterable of PreviewBinding
			Existing preview registrations in the source view.

		Returns
		-------
		Result or None
			Adopted render, or None when the source must be rendered.
		"""
		result=self.render_result(request.key)
		if result is None:return None
		key=(result.key,tab.zoom,result.png)
		if getattr(widget,'_equation_photo_key',None)!=key:
			for binding in bindings:
				label=binding.widget
				if binding.key==request.key and getattr(label,'_equation_photo_key',None)==key and getattr(label,'_equation_photo',None) is not None:
					widget._equation_photo=label._equation_photo
					widget._equation_photo_key=key
					break
		self.show_equation_result(widget,result,tab,draft=True)
		return result

	def show_equation_result(self,widget: tk.Widget,result: Result,tab: PreviewView,*,draft: bool=False) -> None:
		"""Contain bad image data so one preview cannot stop the GUI poll loop.

			Parameters
			----------
			widget : tkinter.Widget
				Widget whose appearance, geometry or bindings are updated.
			result : Result
				Rendered PNG or diagnostic to display.
			tab : PreviewView
				Document tab whose resources or lifecycle are being updated.
			draft : bool, optional
				Whether to display the full diagnostic in an open staged editor.
				Defaults to ``False``.
			"""
		error = result.error
		if not error:
			try:
				if not result.png: raise ValueError('No equation image was returned.')
				key = result.key,tab.zoom,result.png
				photo = getattr(widget,'_equation_photo',None)
				if photo is None or getattr(widget,'_equation_photo_key',None) != key:
					photo = self.app.photo(result,tab)
				# A native Tk label stores only an image name, not its Python owner.
				# Keep ownership on the label, independent of cache pruning.
				if not getattr(widget,'_equation_photo_binding',False):
					widget.bind('<Destroy>',self.app.release_equation_photo,add=True)
					widget._equation_photo_binding = True
				widget._equation_photo = photo
				widget._equation_photo_key = key
				changed=str(photo) not in self.app.tk.splitlist(widget.cget('image')) or bool(widget.cget('text'))
				if changed:
					widget.configure(image=photo,text='')
				widget._equation_image_name = str(photo)
				widget._equation_error = ''
				if changed:widget.event_generate('<<EquationPreviewChanged>>',when='tail')
				return
			except (OSError,ValueError,Image.DecompressionBombError) as problem:
				error = str(problem) or type(problem).__name__
		widget._equation_photo = widget._equation_photo_key = None
		widget._equation_image_name = ''
		widget.configure(image='',text=error[:1200] if draft else '[Equation error — click to edit]')
		widget._equation_error = error.splitlines()[0] if error else ''
		widget.event_generate('<<EquationPreviewChanged>>',when='tail')
		if not draft and not getattr(widget,'_equation_error_binding',False):
			widget.bind('<Enter>',lambda e:self.app.status.set(e.widget._equation_error) if e.widget._equation_error else None,add=True)
			widget._equation_error_binding = True

	def retain_render_results(self, sessions: Iterable[ComponentController]) -> None:
		"""Pin only results used by live views, without copying the render cache.

			Parameters
			----------
			sessions : iterable of ComponentController
				Live document and fragment controllers whose previews must remain
				pinned.
			"""
		used = {binding.key for session in sessions for binding in session.preview_bindings}
		used.update(request.key for requests in self.auxiliary_requests.values() for request in requests)
		used.update(session.draft.key for session in sessions if isinstance(session.draft, InlineEquation) and session.draft.key is not None)
		for session in sessions:
			if isinstance(session.draft,InlineEquation) and session.draft.result is not None:
				result=session.draft.result;used.add(result.key);self.results[result.key]=result
		for key in self.results.keys() - used:
			del self.results[key]
		for key in used:
			if key not in self.results:
				result = self.renderer.cache.get(key)
				if result is not None: self.results[key] = result

	def refresh_images(self) -> None:
		"""Refresh the images."""
		if self.app.draft is not None:
			return
		self.app.begin_reference_loading()
		self.renderer.clear()
		self.results.clear()
		# Explicit refresh replaces previews; ordinary edits preserve them.
		for view in self.app.active_tab.views:view.editor._document=None
		self.app.changed(self.app.editor.source_offset("insert"))

	def refresh_figure_previews(self) -> None:
		"""Refresh body previews for both figures and configured commands."""
		def refresh(session: tyx.ui.components.body_preview.BlockBodyPreview|tyx.ui.components.folded.ReadOnlyPreview|ComponentController) -> None:
			"""Refresh the refresh figure previews from its current state.

			Parameters
			----------
			session : tyx.ui.components.body_preview.BlockBodyPreview | tyx.ui.components.folded.ReadOnlyPreview | ComponentController
				Shared document or editing session for this operation.
			"""
			for view in getattr(session.editor, '_views', {}).values():
				if view.span.kind in ('figure', 'custom_command') and not view.draft:view.widget.refresh_preview()
				# Hidden source fallbacks may become visible after an error or toggle.
				for preview in getattr(view.widget, 'preview_sessions', ()):refresh(preview)
		for session in self.app.all_sessions():refresh(session)
		self.app.queue_rendering()

	def refresh_equation_previews(self) -> None:
		"""Requeue previews at the new settings without rebuilding document widgets."""
		for session in self.app.render_sessions():
			for view in getattr(session.editor, '_views', {}).values():
				if view.span.kind == 'equation' and not view.draft:
					request = session.equation_request(view.span)
					view.widget.render_request = request
					view.widget.preview_binding.reset(request)
			session.requests = [view.widget.render_request for view in getattr(session.editor, '_views', {}).values() if view.span.kind == 'equation' and not view.draft]
			if isinstance(session.draft, InlineEquation): session.draft.request_preview()
		self.app.queue_rendering()

	def poll(self) -> bool:
		"""Collect completed preview controller work and dispatch pending results.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		sessions = tuple(self.app.render_sessions())
		self.renderer.poll()
		self.app.retain_render_results(sessions)
		for consumer in tuple(self.auxiliary_requests):consumer.deliver_previews()
		# A warm cache can contain hundreds of images. Bound the work done in
		# this event-loop turn so typing and scrolling keep repainting.
		deadline = perf_counter() + 0.008
		for session in sessions:
			for card in session.preview_bindings:
				label, key, populated = card.widget, card.key, card.populated
				result = self.results.get(key)
				if populated or result is None or not label.winfo_exists():
					continue
				if perf_counter() >= deadline:
					break
				handler = card.sink
				if handler is not None:handler(result)
				else:self.app.show_equation_result(label,result,session.document_tab)
				card.populated = True
				session.invalidate_layout()
			draft = session.draft
			if isinstance(draft, InlineEquation):
				result = self.results.get(draft.key)
				if result is not None and result is not draft.result:
					draft.result = result
					self.app.show_equation_result(draft.preview,result,session.document_tab,draft=True)
					session.invalidate_layout()


		# Track handles when assigning previews rather than querying every Tk
		# label on every idle poll (including thousands of unchanged equations).
		used_photos = {getattr(binding.widget,'_equation_image_name','') for session in sessions for binding in session.preview_bindings}
		used_photos.update(getattr(session.draft.preview,'_equation_image_name','') for session in sessions if isinstance(session.draft,InlineEquation))
		for key, photo in tuple(self.photos.items()):
			if str(photo) not in used_photos: del self.photos[key]
		busy = self.renderer.active is not None or bool(self.renderer.pending)
		cached_waiting = any(not binding.populated and binding.key in self.results and binding.widget.winfo_exists() for session in sessions for binding in session.preview_bindings)
		self.cached_waiting = cached_waiting
		return busy or cached_waiting

	def close(self) -> None:
		"""Close the preview controller and release its resources."""
		if self.closed: return
		self.closed = True
		if self.queue_timer is not None: self.app.after_cancel(self.queue_timer)
		self.queue_timer = None
		self.renderer.close()
		self.auxiliary_requests.clear()
		self.request_cache.clear()
		self.photos.clear()
		self.results.clear()
