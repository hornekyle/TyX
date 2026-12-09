"""Open ready documents without blank projections or global style broadcasts."""
from __future__ import annotations
from pathlib import Path
from typing import Any, TYPE_CHECKING
from tkinter import ttk
import pytest
from tests.ui.test_gui import app, wait_for, pytestmark
from tyx.ui.editor.text import WritingText
from tyx.ui.markdown.editor import MarkdownText

if TYPE_CHECKING:
	from tyx.ui.app import Application


@pytest.mark.parametrize('suffix,source',[('.typ','= Loaded\nBody\n'),('.md','# Loaded\nBody\n')])
def test_open_builds_only_final_document_and_navigation_once(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch,suffix: str,source: str) -> None:
	"""Verify open builds only final document and navigation once.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	suffix : str
		Trailing content or identifier suffix retained by the operation.
	source : str
		Source text or source resource consumed by the operation.
	"""
	app.deiconify();app.editor.insert('1.0','Retain unsaved edits');app.update()
	previous=app.document;path=tmp_path/('loaded'+suffix);path.write_text(source)
	projections=[];refreshes=[];styles=[]
	def no_blank() -> None:
		"""Return the no blank for the file opening GUI."""
		raise AssertionError('Opening created an intermediate blank document')
	monkeypatch.setattr(app,'new',no_blank)
	kind=WritingText if suffix=='.typ' else MarkdownText;project=kind.project
	def projection(self: WritingText,*args: Any,**kwargs: Any) -> bool:
		"""Return the projection for the file opening GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		bool
			The projection for the file opening GUI.
		"""
		projections.append(self.app.document.text);return project(self,*args,**kwargs)
	monkeypatch.setattr(kind,'project',projection)
	refresh=app.references.refresh_index
	def navigation() -> None:
		"""Return the navigation for the file opening GUI."""
		refreshes.append(1);refresh()
	monkeypatch.setattr(app.references,'refresh_index',navigation)
	configure=ttk.Style.configure;mapping=ttk.Style.map
	def configure_style(self: ttk.Style,name: str,**kwargs: Any) -> Any:
		"""Configure the style.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if kwargs and name.startswith('View'):styles.append(name)
		return configure(self,name,**kwargs)
	def map_style(self: ttk.Style,name: str,query_opt: str | None=None,**kwargs: Any) -> Any:
		"""Map the style.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		query_opt : str | None, optional
			Test case query opt supplied to this regression check.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		if kwargs and name.startswith('View'):styles.append(name)
		return mapping(self,name,query_opt,**kwargs)
	monkeypatch.setattr(ttk.Style,'configure',configure_style);monkeypatch.setattr(ttk.Style,'map',map_style)
	app.open_path(path);app.update()
	assert projections==[source] and refreshes==[1] and not styles
	assert previous.text=='Retain unsaved edits' and previous.dirty
	assert len(app.tabs)==2 and app.document.text==source


def test_pdf_open_does_not_run_typst_project_indexing(app: Application,tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify PDF open does not run Typst project indexing.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tests.services.test_pdf import make_bookmarked_pdf
	app.deiconify();app.update()
	path=tmp_path/'bookmarks.pdf';make_bookmarked_pdf(path)
	def no_source_index(*args: Any,**kwargs: Any) -> None:
		"""Return the no source index for the file opening GUI.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**kwargs : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		raise AssertionError('PDF used Typst project indexing')
	monkeypatch.setattr(app.references.project,'collect',no_source_index)
	app.open_path(path)
	wait_for(app,lambda:len(app.dock_host.panels['outline'].bookmarks)==4)
