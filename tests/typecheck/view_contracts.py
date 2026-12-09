"""Verify interface conformance and preserve concrete registry types."""
from __future__ import annotations
from tyx.application.documents import DocumentSession
from tyx.application.workspace import DocumentWorkspace
from tyx.application.view_contracts import RegisteredView
from tyx.ui.editor.contracts import EditorView
from tyx.ui.preview.contracts import PreviewView
from tyx.ui.workspace.view import DocumentView


def registration(view: DocumentView) -> RegisteredView:
	"""Check that real panes expose the registration identity capability.

	Parameters
	----------
	view : DocumentView
		Concrete pane whose structural conformance is checked.

	Returns
	-------
	RegisteredView
		The same pane through the declared capability or registry type.
	"""
	return view


def editing(view: DocumentView) -> EditorView:
	"""Check fonts, scale, source root and sibling-draft capabilities.

	Parameters
	----------
	view : DocumentView
		Concrete pane whose structural conformance is checked.

	Returns
	-------
	EditorView
		The same pane through the declared capability or registry type.
	"""
	return view


def preview(view: DocumentView) -> PreviewView:
	"""Check the zoom-only interface used by preview presentation.

	Parameters
	----------
	view : DocumentView
		Concrete pane whose structural conformance is checked.

	Returns
	-------
	PreviewView
		The same pane through the declared capability or registry type.
	"""
	return view


def primary_view(view: DocumentView) -> DocumentView:
	"""Keep the exact pane type when passing through generic registries.

	Parameters
	----------
	view : DocumentView
		Concrete pane whose structural conformance is checked.

	Returns
	-------
	DocumentView
		The same pane through the declared capability or registry type.
	"""
	session: DocumentSession[DocumentView]=view.session
	workspace=DocumentWorkspace[DocumentView]()
	workspace.add(session)
	return session.primary_view
