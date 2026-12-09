"""Raw-token recognition and persistent font settings."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import pytest
from tyx.core.syntax import Index
from tyx.settings.preferences import Preferences
from tyx.ui.editor.fonts import DEFAULT_FONTS


@pytest.mark.parametrize('source,kind',[
	('`inline`','raw_inline'),('`two\nlines`','raw_inline'),('``','raw_inline'),
	('```python print(1)```','raw_inline'),('```python\nprint(1)\n```','raw_block'),
	('````text\n```literal```\n````','raw_block')])
def test_raw_kinds_and_literal_syntax(source: str,kind: str) -> None:
	"""Verify raw kinds and literal syntax.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	kind : str
		Category identifying the source construct or requested operation.
	"""
	index=Index(source)
	assert len(index.raw)==1
	assert index.raw[0].kind==kind
	assert source[index.raw[0].start:index.raw[0].end]==source
	assert not index.prose_ranges


def test_raw_ranges_ignore_comments_strings_escapes_and_recurse_into_content() -> None:
	"""Verify raw ranges ignore comments strings escapes and recurse into content."""
	source='// `not raw`\n#let s = "`not raw`"\n\\`escaped\n#figure(caption:[`caption`])[```text\nbody\n```]'
	index=Index(source)
	assert [source[span.start:span.end] for span in index.raw]==['`caption`','```text\nbody\n```']
	assert Index('#let r = `raw`').raw[0].kind=='raw_inline'


def test_fonts_and_raw_colors_persist_without_resetting_other_preferences(tmp_path: Path) -> None:
	"""Verify fonts and raw colors persist without resetting other preferences.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'prefs.json')
	assert prefs.editor_fonts==DEFAULT_FONTS
	assert prefs.editor_colors['raw_inline']==prefs.editor_colors['raw_block']=='#1f77b4'
	fonts={**DEFAULT_FONTS,'body':dict(family='serif',size=14,weight='normal',slant='italic')}
	prefs.save(editor_fonts=fonts,editor_colors={'raw_inline':'#2233ff','raw_block':'#1133aa'})
	prefs.save(mode='icons')
	loaded=Preferences(prefs.path)
	assert loaded.editor_fonts==fonts
	assert loaded.editor_colors['raw_block']=='#1133aa'
	with pytest.raises(ValueError): prefs.save(editor_fonts={'raw':{'size':0}})
