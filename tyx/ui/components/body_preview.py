"""Shared figure and custom-command body images with a source fallback."""
from __future__ import annotations
from tyx.ui.preview.binding import PreviewBinding
from typing import Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.core.commands
	import tyx.core.figures
	import tyx.ui.components.folded
	import tyx.services.rendering


import tkinter as tk
from PIL import Image
from tyx.ui.editor.colors import color_widget, palette
from tyx.services.rendering import Request
from tyx.ui.components.layout import stacked_requested_height


class BlockBodyPreview:
	def __init__(self, master: tk.Frame, owner: tyx.ui.components.folded.BlockPlaceholder, block: tyx.core.commands.CustomCommand|tyx.core.figures.Figure) -> None:
		"""Initialize the block body preview.

		Parameters
		----------
		master : tk.Frame
			Parent Tk widget in the same Tcl interpreter.
		owner : tyx.ui.components.folded.BlockPlaceholder
			Object whose resource use is registered or being updated.
		block : tyx.core.commands.CustomCommand | tyx.core.figures.Figure
			Indexed figure or command whose content is being processed.
		"""
		from tyx.ui.components.folded import ReadOnlyPreview
		self.owner = owner
		self.container = master
		self.container.pack_propagate(False)
		self.container.configure(width=owner.preview_width, height=20)
		self.closed = False
		self.timer = None
		self.has_image = False
		self.failed = False
		self.enabled = None
		self.render_request = None
		self.request_inputs = None
		self.source_frame = tk.Frame(master, borderwidth=0)
		color_widget(self.source_frame, background='folded_background')
		self.source_frame.pack(fill='x')
		self.source = ReadOnlyPreview(self.source_frame, owner, block.body)
		self.picture = tk.Label(master, borderwidth=0, padx=4, pady=2, cursor='hand2')
		color_widget(self.picture, background='folded_background')
		self.picture.bind('<Button-1>', owner.edit)
		self.picture.bind('<Destroy>', owner.session.root_application.release_equation_photo, add=True)
		self.error_label = tk.Label(master, borderwidth=0, padx=4, pady=2, foreground='#808080',
			justify='left', anchor='w', font=owner.session.document_tab.fonts['small'], cursor='hand2')
		color_widget(self.error_label, background='folded_background')
		self.error_label.bind('<Button-1>', owner.edit)
		self.preview_binding = PreviewBinding(self.picture, None, False, request = None, sink=self.show_result)
		self.refresh(block)

	def __getattr__(self, name: str) -> tyx.ui.components.folded.ReadOnlyText:
		# Keep the existing read-only fragment interface for layout/navigation.
		"""Resolve a delegated or lazily provided attribute by name.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		tyx.ui.components.folded.ReadOnlyText
			Value produced by the requested operation.
		"""
		return getattr(self.source, name)

	def refresh(self, block: tyx.core.commands.CustomCommand|tyx.core.figures.Figure|None=None, *, force: bool=False) -> None:
		"""Refresh the block body preview from its current state.

		Parameters
		----------
		block : tyx.core.commands.CustomCommand | tyx.core.figures.Figure | None, optional
			Indexed figure or command whose content is being processed.
		force : bool, optional
			Whether to perform the operation despite an existing cached state.
		"""
		if self.closed:return
		if block is not None:
			document = self.owner.session.document
			self.body = document.text[block.body.start:block.body.end]
			self.imports = document.imports_before(block.span.start)
		self.update_request(force=force)

	def update_request(self, *, force: bool=False) -> None:
		"""Update the request.

		Parameters
		----------
		force : bool, optional
			Whether to perform the operation despite an existing cached state.
		"""
		session = self.owner.session
		root = session.root_application
		option = 'render_figures' if self.owner.source_span.kind == 'figure' else 'render_inline_commands'
		enabled = getattr(root.preferences, option)
		if not enabled:
			if self.enabled is not False:
				if self.timer is not None:self.container.after_cancel(self.timer);self.timer = None
				self.render_request = None
				self.request_inputs = None
				self.preview_binding.reset(None, ready=True)  # Ready without a body-image request.
				self.picture.pack_forget()
				self.picture.configure(image='')
				self.picture._equation_photo = self.picture._equation_photo_key = None
				self.picture._equation_image_name = ''
				self.error_label.pack_forget()
				self.source_frame.pack(fill='x')
				self.has_image = self.failed = False
				self.source.schedule()
				self.owner.schedule_resize()
			self.enabled = False
			return
		self.enabled = True
		ppi = session.editor.winfo_fpixels('1i')
		colors = palette(self.picture)
		inputs = (self.body, self.imports, root.preferences.preview_root, session.document_tab.document.path,
			session.root_path, self.owner.preview_width, session.document_tab.zoom, ppi,
			colors['folded_foreground'], colors['folded_background'])
		if not force and inputs == self.request_inputs:return
		self.request_inputs = inputs
		pixels = max(20, self.owner.preview_width-8)
		width = round(pixels*72/(ppi*session.document_tab.zoom/100), 2)
		setup_error = ''
		from tyx.services.build import working_directory
		try:directory = str(working_directory(root.preferences.preview_root, session.document_tab.document, validate=False))
		except (OSError, ValueError, RuntimeError) as error:
			directory, setup_error = '.', str(error)
		if getattr(session.document_tab,'project_root',''):directory=session.document_tab.project_root;setup_error=''
		request = root.previews.intern_request(Request(self.body, self.imports, directory,
			session.document_tab.zoom, ppi, foreground=palette(self.picture)['folded_foreground'],
			background=palette(self.picture)['folded_background'], kind='figure', width=width, setup_error=setup_error,
			source_directory=session.root_path if session.document_tab.document.path else directory))
		if request.key != self.preview_binding.key:
			self.render_request = request
			self.preview_binding.reset(request)
			self.failed = False
			if self.timer is not None:self.container.after_cancel(self.timer)
			self.timer = self.container.after(120, self.enqueue)

	def enqueue(self) -> None:
		"""Enqueue the block body preview."""
		self.timer = None
		if not self.closed:self.owner.session.root_application.schedule_rendering()

	def set_width(self, width: int) -> None:
		"""Set the width.

		Parameters
		----------
		width : int
			Available or requested horizontal extent.
		"""
		self.source.set_width(width)
		self.error_label.configure(wraplength=max(20, width-8))
		self.refresh()

	def render_sessions(self) -> Iterator[tyx.ui.components.folded.ReadOnlyPreview]:
		# A successful body image already contains all of its nested mathematics.
		# Render nested components when source is visible: disabled or failed PNGs.
		"""Render the sessions.

		Yields
		------
		tyx.ui.components.folded.ReadOnlyPreview
			Successive values produced by this traversal or managed operation.
		"""
		if not self.enabled or self.failed and not self.has_image:
			yield from self.source.render_sessions()

	def fit_height(self) -> None:
		"""Publish the current image/source/error height before its owner measures it."""
		height = stacked_requested_height(self.container)
		width = self.owner.preview_width
		if self.container.winfo_reqheight() != height or self.container.winfo_reqwidth() != width:
			self.container.configure(width=width, height=height)

	def show_result(self, result: tyx.services.rendering.Result) -> None:
		"""Show the result.

		Parameters
		----------
		result : tyx.services.rendering.Result
			Completed result to inspect, retain or display.
		"""
		if self.closed or not self.enabled:return
		root = self.owner.session.root_application
		error = result.error
		if not error:
			try:
				if not result.png:raise ValueError('No preview image was returned.')
				photo = root.photo(result, self.owner.session.document_tab)
				self.picture._equation_photo = photo
				self.picture._equation_photo_key = (result.key, self.owner.session.document_tab.zoom, result.png)
				self.picture._equation_image_name = str(photo)
				if str(photo) not in self.picture.tk.splitlist(self.picture.cget('image')):
					self.picture.configure(image=photo, text='')
				self.source_frame.pack_forget()
				if not self.has_image:self.picture.pack(fill='x', before=self.error_label if self.error_label.winfo_manager() else None)
				self.has_image = True
				self.failed = False
				self.error_label.pack_forget()
			except (OSError, ValueError, tk.TclError, Image.DecompressionBombError) as problem:
				error = str(problem) or type(problem).__name__
		if error:
			self.failed = True
			message = ' '.join(error.strip().splitlines()[0].split()) if error.strip() else 'Body preview failed'
			self.error_label.configure(text=message[:177]+'…' if len(message)>180 else message,
				wraplength=max(20, self.owner.preview_width-8))
			if not self.error_label.winfo_manager():self.error_label.pack(fill='x')
			if not self.has_image:root.schedule_rendering()
		self.owner.schedule_resize()

	def release(self) -> None:
		"""Release the block body preview."""
		if self.closed:return
		self.closed = True
		if self.timer is not None:self.container.after_cancel(self.timer);self.timer = None
		self.preview_binding.sink = None
		self.preview_binding.reset(None, ready=True)
		self.picture._equation_photo = self.picture._equation_photo_key = None
		self.source.release()
		self.request_inputs = self.render_request = None
		self.body = self.imports = ''
		self.owner = None
