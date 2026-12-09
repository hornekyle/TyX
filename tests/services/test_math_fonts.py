from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


from dataclasses import replace
from io import BytesIO
from PIL import Image
import pytest
from tyx.ui.editor.fonts import DEFAULT_FONTS
from tyx.settings.preferences import Preferences
from tyx.services.rendering import Request, render_equation


def test_math_preferences_migrate_persist_and_validate(tmp_path: Path) -> None:
	"""Verify math preferences migrate persist and validate.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	path.write_text('{"editor_fonts":{"body":{"size":14}}}')
	prefs=Preferences(path)
	assert prefs.editor_fonts['math']==DEFAULT_FONTS['math']
	fonts={**prefs.editor_fonts,'math':dict(family='STIX Two Math',size=17,weight='bold',slant='italic')}
	prefs.save(editor_fonts=fonts)
	prefs.save(tab_width=8)
	assert Preferences(path).editor_fonts==fonts
	with pytest.raises(ValueError): prefs.save(editor_fonts={'math':{'size':0}})


def test_math_size_and_zoom_render_natively() -> None:
	"""Verify math size and zoom render natively."""
	request=Request('$ x^2 + sum_(i=1)^n i $')
	dimensions=[]
	for r in (request,replace(request,math_size=22),replace(request,zoom=200)):
		result=render_equation(r)
		assert not result.error,result.error
		with Image.open(BytesIO(result.png)) as image: dimensions.append(image.size)
	assert dimensions[1][0]>dimensions[0][0]*1.5
	assert dimensions[2][0]>=dimensions[0][0]*1.9
	for setting in (dict(math_family='STIX Two Math'),dict(math_size=12),dict(math_weight='bold'),dict(math_style='italic')):
		assert replace(request,**setting).key!=request.key


def test_math_family_is_escaped_and_passed_to_typst(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify math family is escaped and passed to Typst.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import rendering as render
	captured=[]
	monkeypatch.setattr(render,'compile_pages',lambda source,*a,**kw:captured.append(source) or (b'png',))
	request=Request('$x$',math_family='A "math" font',math_size=15,math_weight='bold',math_style='italic')
	assert not render_equation(request).error
	assert 'font: "A \\"math\\" font", size: 15pt, weight: "bold", style: "italic"' in captured[0]
