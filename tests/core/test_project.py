"""Include resolution uses source locations and live tab buffers."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from tyx.core.document import Document
from tyx.core.project import ProjectIndex, includes


def test_recursive_includes_live_buffers_and_cycles(tmp_path: Path) -> None:
	"""Verify recursive includes live buffers and cycles.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	(tmp_path/'parts').mkdir()
	main = tmp_path/'main.typ'
	child = tmp_path/'parts'/'child.typ'
	main.write_text('#include "parts/child.typ"\n= Main <main>')
	child.write_text('#include "/main.typ"\n= Disk <child>')
	live = Document('#include "/main.typ"\n= Unsaved <child>',child)
	project = ProjectIndex()
	docs = project.collect(Document.load(main),{child:live},())
	assert len(docs)==2 and docs[1] is live
	assert any('cycle' in issue for issue in project.diagnostics)
	assert docs[1].index.labels[0].name=='child'


def test_comments_strings_dynamic_and_missing_includes(tmp_path: Path) -> None:
	"""Verify comments strings dynamic and missing includes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	source = '// #include "skip.typ"\n`#include "skip.typ"`\n#include "missing.typ"\n#include path\n'
	doc = Document(source,tmp_path/'main.typ')
	assert [value for _,value in includes(doc)]==['missing.typ',None]
	project = ProjectIndex()
	assert project.collect(doc,{},())==[doc]
	assert len(project.diagnostics)==2


def test_included_disk_file_refreshes_and_duplicate_is_indexed_once(tmp_path: Path) -> None:
	"""Verify included disk file refreshes and duplicate is indexed once.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	child = tmp_path/'child.typ'; child.write_text('= Old')
	main = Document('#include "child.typ"\n#include "child.typ"',tmp_path/'main.typ')
	project = ProjectIndex()
	assert len(project.collect(main,{},()))==2
	child.write_text('= Updated heading')
	assert project.collect(main,{},())[1].text=='= Updated heading'


def test_include_discovery_does_not_copy_unrelated_command_bodies() -> None:
	"""Verify include discovery does not copy unrelated command bodies."""
	from types import SimpleNamespace
	from tyx.core.source_types import Span
	class Source(str):
		def __getitem__(self, key: int | slice) -> str:
			"""Return the value associated with the requested index or key.

			Parameters
			----------
			key : int | slice
				Key identifying the requested item or cached result.

			Returns
			-------
			str
				The value associated with the requested index or key.
			"""
			if isinstance(key,slice):raise AssertionError('Copied an unrelated command body')
			return super().__getitem__(key)
	source=Source('#block['+'x'*100000+']')
	document=SimpleNamespace(text=source,index=SimpleNamespace(commands=[Span(0,len(source),'command')]))
	assert list(includes(document))==[]
