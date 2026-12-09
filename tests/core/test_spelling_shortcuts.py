"""Verify spelling boundaries, dictionaries and shortcut settings.

Spelling boundaries, native dictionaries and persistent shortcut
configuration.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from tyx.core.syntax import Index
from tyx.services.spelling import SpellService
from tyx.core.prose import prose_words
from tyx.ui.shortcuts import validate_shortcuts
from tyx.settings.preferences import Preferences
from tyx.ui.editor.indentation import indented_edits
import pytest


def test_prose_excludes_code_math_directives_and_identifiers() -> None:
	"""Verify prose excludes code math directives and identifiers."""
	source='''Readable words #strong[bold prose] $baddmath$ <labell> @referencce
#let variable = [baddcode]
#set text(font: "Baddfont")
#include "baddfile.typ"
#figure(caption: [Caption words], kind: "Baddkind")[Body #image("baddimage")]
`baddraw` // baddcomment
/* baddblock */ Email person@example.com https://example.com/baddurl
#note(title: "Baddtitle")[Custom prose]
'''
	words=[word for _,_,word in prose_words(source,Index(source,['note']))]
	assert words==['Readable','words','bold','prose','Caption','words','Body','Email','Custom','prose']
	assert list(prose_words('argument: [No check]',Index('argument: [No check]',code=True)))==[]


def test_native_dictionary_suggestions_and_ignore() -> None:
	"""Verify native dictionary suggestions and ignore."""
	service=SpellService()
	try:
		if 'en_US' not in service.languages:pytest.skip('No device English dictionary')
		bad=service.request('en_US',['hello','mispellled']).result(10)
		assert 'hello' not in bad and 'mispellled' in bad
		assert 0<len(bad['mispellled'])<=5
		service.ignore('en_US','mispellled')
		assert service.request('en_US',['mispellled']).result(10)=={}
	finally:service.close()


def test_preferences_preserve_spelling_and_shortcuts(tmp_path: Path) -> None:
	"""Verify preferences preserve spelling and shortcuts.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	prefs=Preferences(tmp_path/'settings.json')
	keys=validate_shortcuts({'save':'<Control-Alt-s>','indent':'<Control-i>'})
	prefs.save(spell_enabled=False,spell_language='de_DE',shortcuts=keys)
	prefs.save(default_zoom=120)
	loaded=Preferences(prefs.path)
	assert not loaded.spell_enabled and loaded.spell_language=='de_DE'
	assert loaded.shortcuts['save']=='<Control-Alt-s>' and loaded.shortcuts['indent']=='<Control-i>'
	with pytest.raises(ValueError):validate_shortcuts({'save':'<Control-o>'})
	with pytest.raises(ValueError):validate_shortcuts({'save':'invalid'})


def test_indent_partial_lines_and_selection_ending_at_next_line() -> None:
	"""Verify indent partial lines and selection ending at next line."""
	source='first\n  second\nthird'
	edits,first,last=indented_edits(source,2,source.index('third'))
	assert edits==[(0,0,'\t'),(6,6,'\t')]
	assert indented_edits('\tfirst\n    second',0,17,True)[0]==[(0,1,''),(7,11,'')]


def test_spelling_cache_evicts_old_words_without_losing_recent_results(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify spelling cache evicts old words without losing recent results.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import spelling
	checked: list[str] = []
	class Engine:
		def select(self, language: str) -> None:
			"""Select the engine.

			Parameters
			----------
			language : str
				Language or dictionary identifier for the requested operation.
			"""
			pass
		def check(self, word: str) -> list[str] | None:
			"""Check the condition required by the enclosing regression case.

			Parameters
			----------
			word : str
				Word to inspect, check or add to the dictionary.

			Returns
			-------
			list[str] | None
				Fixture or simulated result consumed by the test.
			"""
			checked.append(word)
			return ['suggestion'] if word=='mistake' else None
		def close(self) -> None:
			"""Close the engine and release its resources."""
			pass
	monkeypatch.setattr(spelling,'detect_languages',lambda: ['en_US'])
	monkeypatch.setattr(spelling,'Enchant',Engine)
	service = SpellService();service.MAX_CACHE_WORDS = 3
	try:
		service.check('en_US',['old','correct','mistake'])
		service.check('en_US',['correct','mistake'])
		service.check('en_US',['new'])
		assert len(service.cache)==3 and ('en_US','old') not in service.cache
		assert service.check('en_US',['correct','mistake'])=={'mistake':['suggestion']}
		assert checked==['old','correct','mistake','new']
		service.ignore('en_US','MISTAKE')
		assert service.check('en_US',['mistake'])=={}
	finally:service.close()
