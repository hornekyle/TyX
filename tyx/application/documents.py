"""Shared state for an open document, independent of its individual panes."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, cast, Generic

from tyx.core.document import Document
from tyx.application.view_contracts import ViewT
from tyx.application.file_types import ViewerBackend, FILE_TYPES

if TYPE_CHECKING:
	from tyx.services.file_observer import DiskSnapshot
	from tyx.services.pdf import PdfService
	from tyx.services.typz import ArchiveProject


@dataclass(eq=False)
class DocumentSession(Generic[ViewT]):
	"""Own the state shared by every view of one open document.

	Parameters
	----------
	document : Document
		Canonical source, disk baseline and undo history.
	identity_number : int
		Stable workspace identity used by all panes of this document.
	zoom : int, optional
		Shared document zoom percentage.
	project_entry : pathlib.Path, optional
		Root document used to resolve included-file navigation.
	import_source : pathlib.Path, optional
		Original LyX file; supplies the initial asset folder and save suggestion.
	file_type : str, optional
		Registered view key. Defaults to typst.
	backend : ViewerBackend, optional
		Shared read-only viewer resources with reload and idempotent close.
	"""
	document: Document
	identity_number: int
	zoom: int = 100
	project_entry: Path | None = None
	import_source: Path | None = None
	file_type: str = 'typst'
	archive: ArchiveProject | None = None
	backend: ViewerBackend | None = None
	views: list[ViewT] = field(default_factory=list, init=False)
	external_change: DiskSnapshot | None = field(default=None, init=False)
	external_review_pending: bool = field(default=False, init=False)

	@property
	def default_suffix(self) -> str:
		"""Return the filename extension appropriate for this document type.

		Returns
		-------
		str
			The filename extension appropriate for this document type.
		"""
		return next((kind.suffixes[0] for kind in FILE_TYPES if kind.key==self.file_type),'.typ')

	@property
	def suggested_name(self) -> str:
		"""Suggest a save filename using the session type and current path.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.document.path.name if self.document.path else self.import_source.with_suffix('.typ').name if self.import_source else 'Untitled'+self.default_suffix

	@property
	def display_name(self) -> str:
		"""Return the session name shown in tabs and navigation panels.

		Returns
		-------
		str
			The session name shown in tabs and navigation panels.
		"""
		if self.archive is not None and self.document.path is not None:return self.document.path.relative_to(self.archive.root).as_posix()+' — '+self.archive.path.name
		return self.suggested_name+(' (imported)' if self.document.path is None and self.import_source else '')

	@property
	def pdf(self) -> PdfService | None:
		# Compatibility for callers of the original PDF-session API.
		"""Return the shared PDF backend for this session when applicable.

		Returns
		-------
		PdfService | None
			The shared PDF backend for this session when applicable.
		"""
		return cast('PdfService | None',self.backend) if self.file_type=='pdf' else None

	@property
	def primary_view(self) -> ViewT:
		"""Return the session view used as its primary editor interface.

		Returns
		-------
		ViewT
			The session view used as its primary editor interface.
		"""
		if not self.views: raise RuntimeError('The document has no attached views.')
		return self.views[0]

	def add_view(self, view: ViewT) -> None:
		"""Register another view sharing this document session.

		Parameters
		----------
		view : ViewT
			View displaying the document or resource.
		"""
		if view.session is not self: raise ValueError('The view belongs to another document session.')
		if view not in self.views: self.views.append(view)

	def remove_view(self, view: ViewT) -> None:
		"""Unregister a view from the shared document session.

		Parameters
		----------
		view : ViewT
			View displaying the document or resource.
		"""
		self.views.remove(view)
