"""Exercise GUI import, unsaved state, original protection and save defaults."""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any
import pytest
from tyx.core.document import Document
from tyx.ui.app import Application
from tyx.ui.controllers.files import messagebox
from tyx.ui.dialogs import files as file_dialogs
from tests.core.test_lyx import native
from tests.core.test_lyx_import import paragraph, inset
from tests.ui.test_gui import app


pytestmark=pytest.mark.skipif(not os.environ.get('DISPLAY'),reason='No Tk display')


def test_open_lyx_is_unsaved_typst_and_first_save_uses_source_folder(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify open LyX is unsaved Typst and first save uses source folder.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'sample.lyx';source=native(paragraph('Section','Imported heading')+paragraph('Standard','Some '+inset('Formula $x$','')))
	path.write_bytes(source);before=path.stat().st_mtime_ns
	owner=app.open_path(path);assert owner is not None
	assert owner.document.path is None and owner.document.dirty
	assert owner.session.import_source==path and owner.project_entry is None
	assert owner.root_path==str(tmp_path)
	assert '= Imported heading' in owner.document.text
	assert len(owner.document.index.equations)==1
	assert 'sample.typ (imported)' in app.notebook.tab(owner.frame,'text')
	assert 'Import LyX…' in [app.file_menu.entrycget(i,'label') for i in range(app.file_menu.index('end')+1) if app.file_menu.type(i)=='command']
	calls: list[dict[str,Any]]=[]
	def save_dialog(**options: Any) -> str:
		"""Save the dialog.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		str
			Fixture or simulated result consumed by the test.
		"""
		calls.append(options);return str(tmp_path/'sample.typ')
	monkeypatch.setattr(file_dialogs,'asksaveasfilename',save_dialog)
	assert app.save()
	assert calls[0]['initialdir']==str(tmp_path) and calls[0]['initialfile']=='sample.typ'
	assert (tmp_path/'sample.typ').read_text()==owner.document.text
	assert path.read_bytes()==source and path.stat().st_mtime_ns==before


def test_import_chooser_preserves_existing_document_and_cancel_is_inert(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify import chooser preserves existing document and cancel is inert.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.document=Document('Original unsaved text');app.changed(0);original=app.active_tab
	path=tmp_path/'input.lyx';path.write_bytes(native(paragraph('Itemize','Imported item')))
	monkeypatch.setattr(file_dialogs,'askopenfilename',lambda **kwargs:str(path))
	assert app.files.import_lyx()=='break'
	assert len(app.tabs)==2 and original.document.text=='Original unsaved text'
	assert app.active_tab is not original and '- Imported item' in app.document.text
	count=len(app.tabs)
	monkeypatch.setattr(file_dialogs,'askopenfilename',lambda **kwargs:'')
	app.files.import_lyx();assert len(app.tabs)==count


def test_malformed_import_leaves_workspace_intact(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify malformed import leaves workspace intact.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	app.document=Document('Keep this');app.changed(0);original=app.document
	path=tmp_path/'broken.lyx';path.write_bytes(b'broken')
	errors: list[str]=[]
	monkeypatch.setattr(messagebox,'showerror',lambda title,text,**kwargs:errors.append(text))
	assert app.open_path(path) is None
	assert app.document is original and len(app.tabs)==1
	assert errors and 'malformed' in errors[0]


def test_save_as_cannot_overwrite_lyx_original(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify save as cannot overwrite LyX original.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'input.lyx';source=native(paragraph('Standard','Text'));path.write_bytes(source)
	owner=app.open_path(path);assert owner is not None
	errors: list[str]=[]
	monkeypatch.setattr(messagebox,'showerror',lambda title,text,**kwargs:errors.append(text))
	assert not app.save_to(path)
	assert path.read_bytes()==source and owner.document.path is None
	assert errors and 'original LyX file' in errors[0]


def test_open_chooser_includes_lyx_filter(app: Application, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify open chooser includes LyX filter.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	path=tmp_path/'input.LYX';path.write_bytes(native(paragraph('Standard','Imported')))
	calls: list[dict[str,Any]]=[]
	def choose(**options: Any) -> str:
		"""Choose the LyX import GUI.

		Parameters
		----------
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		str
			Fixture or simulated result consumed by the test.
		"""
		calls.append(options);return str(path)
	monkeypatch.setattr(file_dialogs,'askopenfilename',choose)
	app.open()
	assert app.document.path is None and app.document.dirty
	from tyx.application.file_types import open_file_filters
	assert calls[0]['filetypes']==open_file_filters()


def test_imported_math_has_native_previews_and_unsupported_math_stays_commented(app: Application, tmp_path: Path) -> None:
	"""Verify imported math has native previews.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.ui.test_gui import wait_for
	path=tmp_path/'math.lyx'
	path.write_bytes(native(paragraph('Standard',inset(r'Formula $\alpha\times\beta$',''))+paragraph('Standard',inset(r'Formula \[','\\frac{1}{x}+\\sum_{i=1}^n i\n\\]'))+paragraph('Standard',inset(r'Formula $\unknown{x}$',''))))
	owner=app.open_path(path);assert owner is not None
	assert '$α × β$' in owner.document.text and '$ frac(1, x) + ∑_(i = 1)^n i $' in owner.document.text
	assert len(owner.document.index.equations)==2
	assert len(owner.editor.equation_widgets)==2
	wait_for(app,lambda:len(app.renderer.cache)>=2)
	assert all(not result.error for result in app.renderer.cache.values())
	assert 'untranslated math' in owner.document.text and r'\unknown{x}' in owner.document.text


def test_numbered_and_embedded_math_imports_keep_complete_preview_spans(app: Application, tmp_path: Path) -> None:
	"""Verify numbered and embedded math imports keep complete preview spans.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.ui.test_gui import wait_for
	path=tmp_path/'numbered.lyx'
	path.write_bytes(native(paragraph('Standard',inset(r'Formula \begin{equation}',r'\frac{a}{b}\label{eq:fraction}\end{equation}'))+paragraph('Standard',inset(r'Formula $\boxed{x}+\text{if $x>0$}$',''))))
	owner=app.open_path(path);assert owner is not None
	assert len(owner.editor.equation_widgets)==2
	assert any(target.label and target.label.name=='eq:fraction' for target in owner.document.index.targets)
	wait_for(app,lambda:len(app.renderer.cache)>=2)
	assert all(not result.error for result in app.renderer.cache.values())


def test_gui_import_saves_requested_table_declarations(app: Application, tmp_path: Path) -> None:
	"""Verify GUI import saves requested table declarations.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_tables import lyx_table
	from tyx.services.compilation import compile_source
	path=tmp_path/'table.lyx'
	data=native(paragraph('Standard',lyx_table([['Parameter','Symbol','Value'],['Length',inset(r'Formula $L$',''),'3.0']],formatting=True)))
	path.write_bytes(data)
	owner=app.open_path(path);assert owner is not None
	assert owner.document.dirty and owner.document.path is None
	assert '#let widths = (1fr,auto,auto)' in owner.document.text
	assert '#let alignment = (left,center,center)' in owner.document.text
	assert '#let header = table.header([Parameter],[Symbol],[Value])' in owner.document.text
	assert '\t[Length], [$L$], [3.0],' in owner.document.text
	assert compile_source(owner.document.text,tmp_path).startswith(b'%PDF')
	assert app.save_to(tmp_path/'table.typ')
	assert (tmp_path/'table.typ').read_text()==owner.document.text and path.read_bytes()==data


def test_imported_float_opens_standard_figure_fields_and_saves(app: Application, tmp_path: Path) -> None:
	"""Verify imported float opens standard figure fields and saves.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from PIL import Image
	from tests.core.test_lyx_floats import caption
	from tyx.services.compilation import compile_source
	Image.new('RGB',(4,4)).save(tmp_path/'image.png')
	image=inset('Graphics','filename image.png')
	float_source=inset('Float figure','status collapsed\nplacement H\nwide true\n'+paragraph('Plain Layout',image+caption('Imported caption','fig:imported')))
	source=native(paragraph('Standard',float_source));path=tmp_path/'float.lyx';path.write_bytes(source)
	owner=app.open_path(path);assert owner is not None
	assert len(owner.editor.figure_widgets)==1
	figure=owner.document.index.figures[0]
	app.open_component(figure.span)
	draft=app.draft
	assert draft.caption.document.text=='Imported caption'
	assert '#image("image.png")' in draft.body.document.text
	assert draft.label.get()=='fig:imported'
	draft.caption.editor.insert('1.0','Edited ');draft.label.set('fig:edited');draft.apply()
	assert app.draft is None
	assert 'caption: [Edited Imported caption]' in owner.document.text
	assert '<fig:edited>' in owner.document.text and 'placement H' not in owner.document.text
	assert compile_source(owner.document.text,tmp_path).startswith(b'%PDF')
	assert app.save_to(tmp_path/'float.typ') and path.read_bytes()==source


def test_note_wrapped_external_plot_is_an_editable_live_figure(app: Application, tmp_path: Path) -> None:
	"""Verify note wrapped external plot is an editable live figure.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_note_floats import external, floating, note
	from tyx.services.compilation import compile_source
	(tmp_path/'plot.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>')
	path=tmp_path/'note-figure.lyx';source=native(paragraph('Standard',note(floating(external('plot'),'Recovered caption','fig:plot'))));path.write_bytes(source)
	owner=app.open_path(path);assert owner is not None
	assert len(owner.editor.figure_widgets)==1
	figure=owner.document.index.figures[0]
	assert figure.label is not None and figure.label.name=='fig:plot'
	app.open_component(figure.span)
	assert app.draft.caption.document.text=='Recovered caption'
	assert '#image("plot.svg")' in app.draft.body.document.text
	app.draft.cancel()
	assert '#note()[' in owner.document.text
	assert compile_source('#let note(body) = body\n'+owner.document.text,tmp_path).startswith(b'%PDF')
	assert app.save_to(tmp_path/'note-figure.typ') and path.read_bytes()==source


def test_import_discards_front_matter_and_indexes_heading_references(app: Application, tmp_path: Path) -> None:
	"""Verify import discards front matter and indexes heading references.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_floats import label
	from tests.core.test_lyx_labels import reference
	header='\\begin_preamble\n\\newcommand{\\hidden}{Discarded preamble}\n\\end_preamble\n'
	body=paragraph('Title','Discarded title')+paragraph('Section','Retained heading'+label('sec:kept'))
	body+=paragraph('Standard','See '+reference('sec:kept')+'.')
	path=tmp_path/'labels.lyx';original=native(body,header);path.write_bytes(original)
	owner=app.open_path(path);assert owner is not None
	assert 'Discarded' not in owner.document.text and 'begin_header' not in owner.document.text
	assert {target.label.name for target in owner.document.index.targets if target.label}=={'sec:kept'}
	assert owner.document.index.problems==([],[])
	assert len(owner.document.index.references)==1
	assert app.save_to(tmp_path/'labels.typ') and path.read_bytes()==original


def test_pythontex_and_nested_unknown_wrappers_import_and_save(app: Application, tmp_path: Path) -> None:
	"""Verify pythontex and nested unknown wrappers import and save.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_pythontex import python_inset
	from tyx.services.compilation import compile_source
	code=python_inset('PyCode',['for value in values:','    print(value)'],'session')
	body=paragraph('UnknownOuter',inset('Future Inner',paragraph('Plain Layout',code)))
	path=tmp_path/'pythontex.lyx';source=native(body);path.write_bytes(source)
	owner=app.open_path(path);assert owner is not None
	assert '#UnknownOuter()[' in owner.document.text and '#Future-Inner()[' in owner.document.text
	assert '#PyCode([session\n])[' in owner.document.text
	assert 'for value in values:\n    print(value)' in owner.document.text
	setup='#let UnknownOuter(body) = body\n#let Future-Inner(body) = body\n#let PyCode(session, body) = body\n'
	assert compile_source(setup+owner.document.text,tmp_path).startswith(b'%PDF')
	assert app.save_to(tmp_path/'pythontex.typ') and path.read_bytes()==source


def test_raw_ert_pythontex_calls_import_inside_nested_custom_wrappers(app: Application, tmp_path: Path) -> None:
	"""Verify raw ert pythontex calls import inside nested custom wrappers.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	from tests.core.test_lyx_labels import raw
	from tyx.services.compilation import compile_source
	inner=inset('Flex ICMHintBox',paragraph('Plain Layout',raw(r'\PYV{numpy.arctan2}')))
	body=paragraph('Standard',inset('Flex ICMProblem',paragraph('Plain Layout','Use '+raw(r'\pyv{weight}')+inner)))
	path=tmp_path/'raw-pythontex.lyx';original=native(body);path.write_bytes(original)
	owner=app.open_path(path);assert owner is not None
	assert owner.document.text.count('#PyV()[')==2
	assert '`weight`' in owner.document.text and '`numpy.arctan2`' in owner.document.text
	assert 'LyX LaTeX' not in owner.document.text
	setup='#let ICMProblem(body) = body\n#let ICMHintBox(body) = body\n#let PyV(body) = body\n'
	assert compile_source(setup+owner.document.text,tmp_path).startswith(b'%PDF')
	assert app.save_to(tmp_path/'raw-pythontex.typ') and path.read_bytes()==original
