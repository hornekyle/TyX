"""Construct only registered document views; keep optional viewers lazy."""
from __future__ import annotations
from importlib import import_module
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
	from tyx.ui.app import Application
	from tyx.ui.workspace.view import DocumentView
	from tyx.application.documents import DocumentSession


VIEW_TYPES = {
	'text': ('tyx.ui.plain','PlainView'),
	'typst': ('tyx.ui.workspace.view','DocumentView'),
	'image': ('tyx.ui.image.view','ImageView'),
	'pdf': ('tyx.ui.pdf.view','PdfView'),
	'markdown': ('tyx.ui.markdown.view','MarkdownView'),
}


def create_view(app: Application, session: DocumentSession[DocumentView] | None=None) -> DocumentView:
	"""Create a pane for an existing session or a new Typst document.

	Parameters
	----------
	app : Application
		Workspace owner.
	session : DocumentSession, optional
		Existing document and its registered file-type key.

	Returns
	-------
	DocumentView
		Unattached pane using the registered implementation.
	"""
	kind=session.file_type if session is not None else 'typst'
	if kind not in VIEW_TYPES:raise ValueError(f'No view is registered for {kind}.')
	module,name=VIEW_TYPES[kind]
	view_class=cast('type[DocumentView]',getattr(import_module(module),name))
	return view_class(app,session=session)
