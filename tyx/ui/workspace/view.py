"""Independent document controllers and zoom fonts for notebook tabs."""
from __future__ import annotations
from tyx.ui.editor.editing import EditorController
from typing import Iterable, TYPE_CHECKING
if TYPE_CHECKING:
	from tyx.ui.panels.navigation import NavigationPanel
	from PIL import ImageTk
	from tyx.services.file_observer import DiskSnapshot
	from tyx.ui.dialogs.external import ExternalReview

if TYPE_CHECKING:
	from tyx.services.rendering import Renderer
	from tyx.services.rendering import Request
	import pathlib
	import tyx.ui.app
	import tyx.ui.workspace.layout


from pathlib import Path
import tkinter as tk
from tkinter import ttk, font

from tyx.ui.editor.editing import ComponentController
from tyx.core.document import Document
from tyx.application.documents import DocumentSession
from tyx.ui.workspace.resources import DocumentPresentation
from tyx.ui.editor.fonts import font_spec
from tyx.ui.editor.text import WritingText
from tyx.ui.editor.gutter import LineNumbers
from tyx.ui.editor.scrolling import scroll_view


class DocumentView(ComponentController):
	editor_type=WritingText
	typst_commands=True
	supports_source_mode=True
	supports_references=True

	def __init__(self, app: tyx.ui.app.Application, owner: DocumentView | None = None, *, session: DocumentSession[DocumentView] | None = None) -> None:
		self.editing = EditorController(self)
		self.root_application = app
		self.document_tab = self
		if owner is not None:
			if session is not None and session is not owner.session: raise ValueError('Conflicting document sessions.')
			session = owner.session
		if session is None:
			session = DocumentSession[DocumentView](Document(inline_commands=app.inline_commands), app.next_document_identity, app.preferences.default_zoom)
			app.next_document_identity += 1
		self.session = session
		first = not session.views
		if first:
			from tyx.ui.workspace.layout import identity_image
			color, photo = identity_image(app, session.identity_number)
			self.presentation = DocumentPresentation(identity_color=color, identity_photo=photo)
		else:
			self.presentation = session.primary_view.presentation
		session.add_view(self)
		self.status = app.status
		self.draft = self.editing_span = None
		self.preview_bindings, self.requests = [], []
		self.source_mode = tk.BooleanVar(master=app, value=False)
		self.loading_document, self.references_ready = False, False
		self.reference_ready_timer = None
		if first: self.refresh_fonts()

	@property
	def owner_doc(self) -> DocumentView:
		return self.session.primary_view

	@property
	def views(self) -> list[DocumentView]:
		return self.session.views

	@property
	def identity_number(self) -> int:
		return self.session.identity_number

	@property
	def identity_color(self) -> str:
		return self.presentation.identity_color

	@property
	def identity_photo(self) -> ImageTk.PhotoImage | None:
		return self.presentation.identity_photo

	@identity_photo.setter
	def identity_photo(self, value: ImageTk.PhotoImage | None) -> None:
		self.presentation.identity_photo = value

	@property
	def fonts(self) -> dict[str, font.Font]:
		return self.presentation.fonts

	@property
	def frame(self) -> ttk.Frame:
		assert self.presentation.frame is not None
		return self.presentation.frame

	@frame.setter
	def frame(self, value: ttk.Frame) -> None:
		self.presentation.frame = value

	@property
	def external_change(self) -> DiskSnapshot | None:
		return self.session.external_change

	@external_change.setter
	def external_change(self, value: DiskSnapshot | None) -> None:
		self.session.external_change = value

	@property
	def external_review_pending(self) -> bool:
		return self.session.external_review_pending

	@external_review_pending.setter
	def external_review_pending(self, value: bool) -> None:
		self.session.external_review_pending = value

	@property
	def external_review_window(self) -> ExternalReview | None:
		return self.presentation.review_window

	@external_review_window.setter
	def external_review_window(self, value: ExternalReview | None) -> None:
		self.presentation.review_window = value

	@property
	def document(self) -> Document:return self.session.document
	@document.setter
	def document(self,value: Document) -> None:self.session.document=value
	@property
	def project_entry(self) -> pathlib.Path|None:return self.session.project_entry
	@project_entry.setter
	def project_entry(self,value: pathlib.Path|None) -> None:self.session.project_entry=value
	@property
	def zoom(self) -> int:return self.session.zoom
	@zoom.setter
	def zoom(self,value: int) -> None:self.session.zoom=value

	def refresh_fonts(self) -> None:
		specs={role:font_spec(self.root_application,role) for role in ('body','raw','heading')}
		defaults={}
		for key, name in (('text','TkTextFont'),('code','TkFixedFont'),('raw','TkFixedFont'),('small','TkSmallCaptionFont'),('heading','TkDefaultFont'),('strong','TkTextFont')):
			if name not in defaults:defaults[name]=font.nametofont(name,root=self.root_application).actual()
			actual=defaults[name].copy()
			if key!='small': actual.update(specs['heading' if key=='heading' else 'raw' if key in ('code','raw') else 'body'])
			if key=='strong': actual.update(weight='bold')
			size = actual['size']
			actual['size'] = max(1,round(abs(size)*self.zoom/100))*(1 if size>=0 else -1)
			if key in self.fonts:
				self.fonts[key].configure(**actual)
			else:
				self.fonts[key] = font.Font(root=self.root_application, **actual)
		for base in ('text','heading','strong'):
			for bold in (0,1):
				for italic in (0,1):
					key=f'markup_{base}_{bold}_{italic}';actual=self.fonts[base].actual().copy()
					if bold:actual['weight']='bold'
					if italic:actual['slant']='roman' if actual['slant']!='roman' else 'italic'
					if key in self.fonts:self.fonts[key].configure(**actual)
					else:self.fonts[key]=font.Font(root=self.root_application,**actual)

	@property
	def project_root(self) -> str:
		"""Return the explicit root for archive-backed preview requests.

		Returns
		-------
		str
			Archive extraction root, or an empty string for ordinary files.
		"""
		return str(self.session.archive.root) if self.session.archive is not None else ''

	@property
	def root_path(self) -> str:
		origin=self.document.path or self.session.import_source
		return str(origin.parent if origin else Path.cwd())

	@property
	def renderer(self) -> Renderer:
		return self.root_application.renderer

	def attach(self, notebook: ttk.Notebook,*,project: bool=True) -> None:
		self.frame = ttk.Frame(notebook,height=1)
		notebook.add(self.frame,text='Untitled',image=self.identity_photo,compound='left')
		self.attach_view(self.root_application.workspace)
		if project:self.editor.project()

	def attach_view(self,parent: tyx.ui.workspace.layout.ViewWorkspace) -> None:
		self.view_frame = tk.Frame(parent,highlightthickness=2,borderwidth=0)
		self.root_application.workspace.decorate(self)
		self.body_frame = ttk.Frame(self.view_frame)
		self.body_frame.pack(fill='both',expand=True)
		self.create_view_content()
		self.create_view_controls(self.type_controls)
		if not self.type_controls.winfo_children():self.control_slot.pack_forget()

	def create_view_content(self) -> None:
		self.editor = self.editor_type(self.body_frame, self, font=self.fonts['text'])
		self.external_banner = ttk.Frame(self.body_frame,padding=4)
		self.external_label = ttk.Label(self.external_banner,wraplength=850,justify='left')
		self.external_label.pack(side='top',anchor='w')
		actions=ttk.Frame(self.external_banner);actions.pack(fill='x')
		from tyx.ui.icons import IconButton
		self.external_review = IconButton(actions,text='Review / Merge…',command=lambda: self.root_application.review_disk(self.owner_doc))
		self.external_reload = IconButton(actions,text='Reload from Disk',icon_action='reset',command=lambda: self.root_application.reload_disk(self.owner_doc))
		self.external_recreate = IconButton(actions,text='Recreate File',icon_action='save',command=lambda: self.root_application.recreate_disk(self.owner_doc))
		for button in (self.external_review,self.external_reload):button.pack(side='left',padx=2)
		IconButton(actions,text='Save As…',icon_action='save',command=lambda: (self.root_application.activate_tab(self.owner_doc,view=self),self.root_application.save_as())).pack(side='left',padx=2)
		IconButton(actions,text='Keep Editing',icon_action='cancel',command=self.external_banner.pack_forget).pack(side='left',padx=2)
		self.gutter = LineNumbers(self.body_frame,self.editor)
		self.gutter.pack(side='left', fill='y')
		bar = ttk.Scrollbar(self.body_frame, command=lambda *args: scroll_view(self.editor,*args))
		def scroll(first: str,last: str) -> None:
			bar.set(first,last)
			self.gutter.schedule()
		self.editor.configure(yscrollcommand=scroll)
		bar.pack(side='right',fill='y')
		self.editor.pack(fill='both',expand=True)

	def populate_outline(self, panel: NavigationPanel) -> bool:
		"""Allow a specialized viewer to supply its document outline.

		Parameters
		----------
		panel : NavigationPanel
			Shared document outline panel.

		Returns
		-------
		bool
			Whether this view supplied its own outline.
		"""
		return False

	def create_view_controls(self, toolbar: ttk.Frame) -> None:
		"""Populate the shared pane header with controls for this view type.

		Parameters
		----------
		toolbar : tkinter.ttk.Frame
			Header slot preceding the shared splitting and pane controls.
		"""
		if self.supports_source_mode:
			self.source_toggle=ttk.Checkbutton(toolbar,text='Source view',variable=self.source_mode,command=self.toggle_source)
			self.source_toggle.pack(side='left',padx=2)

	def insert_heading(self) -> None:
		self.insert_text('\n= Heading\n')

	def insert_table(self) -> None:
		self.insert_text('\n#figure(caption: [Table caption])[\n\t#table(columns: 2, [A], [B], [1], [2])\n]\n')

	def set_view_zoom(self, value: int) -> bool:
		return False

	def refresh_view(self) -> bool:
		if self.session.backend is None:return False
		self.session.backend.reload();return True

	def changed(self,cursor: int=0) -> None:
		self.root_application.document_changed(self,cursor)

	def focus_editor(self) -> None:
		self.editor.focus_set()

	def finish_draft(self) -> bool:
		return all(ComponentController.finish_draft(view) for view in list(self.owner_doc.views))

	def document_break_group(self) -> None:
		self.document._group = None

	def queue_rendering(self,extra: Iterable[Request]=()) -> None:
		self.root_application.queue_rendering(extra)

	def undo(self) -> str:
		return self.undo_local()

	def redo(self) -> str:
		return self.undo_local(True)

	def pick_reference(self) -> str:
		self.editor.focus_set()
		return self.root_application.pick_reference()

	def dispose_view(self) -> None:
		if self.reference_ready_timer is not None:
			self.root_application.after_cancel(self.reference_ready_timer)
			self.reference_ready_timer=None
		self.view_frame.destroy()
		self.source_mode = self.status = None

	def destroy(self) -> None:
		if self.session.backend is not None:self.session.backend.close()
		if self.external_review_window is not None:
			if self.external_review_window.winfo_exists():self.external_review_window.destroy()
			self.external_review_window=None
		self.external_review_pending=False
		observer=getattr(self.root_application,'external_files',None)
		if observer is not None:observer.forget(self)
		for view in list(self.views):view.dispose_view()
		self.views.clear();self.frame.destroy();self.fonts.clear();self.identity_photo=None


# Compatibility name for callers importing the former combined tab/view class.
DocumentTab = DocumentView
