"""Existing type routing stays explicit while viewer seams remain reusable."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.application.file_types import FILE_TYPES, file_type, open_file_filters
from tyx.application.documents import DocumentSession
from tyx.core.document import Document


def test_only_existing_file_types_are_registered() -> None:
	"""Verify only existing file types are registered."""
	assert {kind.key for kind in FILE_TYPES}=={'typst','markdown','lyx','pdf','typz','image'}
	assert {suffix for kind in FILE_TYPES for suffix in kind.suffixes}=={'.typ','.md','.markdown','.mdown','.mkd','.lyx','.pdf','.typz','.png','.jpg','.jpeg','.jpe','.gif','.bmp','.dib','.tif','.tiff','.webp','.ico','.avif','.svg'}
	assert file_type(Path('example.PDF')).action=='view'
	assert file_type('example.LYX').action=='import'
	assert file_type('example.typ').action=='edit'
	assert file_type('example.png').action=='view' and file_type('example.SVG').key=='image'
	assert open_file_filters()[0]==('Documents','*.typz *.typ *.md *.markdown *.mdown *.mkd *.lyx *.png *.jpg *.jpeg *.jpe *.gif *.bmp *.dib *.tif *.tiff *.webp *.ico *.avif *.svg *.pdf')


def test_viewer_session_contract_is_not_specific_to_pdf() -> None:
	"""Verify viewer session contract is not specific to PDF."""
	class Backend:
		def reload(self) -> None:
			"""Reload the backend."""
			pass
		def close(self) -> None:
			"""Close the backend and release its resources."""
			pass
	backend=Backend();session=DocumentSession(Document(),1,file_type='unregistered',backend=backend)
	assert session.backend is backend and session.pdf is None
	from tyx.ui.workspace.factory import create_view
	with pytest.raises(ValueError,match='No view is registered'):create_view(None,session)
