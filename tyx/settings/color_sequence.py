"""Matplotlib's standard Tableau 10 accents, without a Matplotlib dependency."""
from __future__ import annotations
TAB10 = dict(blue='#1f77b4', orange='#ff7f0e', green='#2ca02c', red='#d62728',
	purple='#9467bd', brown='#8c564b', pink='#e377c2', gray='#7f7f7f', olive='#bcbd22', cyan='#17becf')
SEQUENCE = tuple(TAB10.values())


def tint(color: str, white: float=.82) -> str:
	"""Mix an accent with white for a readable source-line background.

	Parameters
	----------
	color : str
		Six-digit hexadecimal RGB color, including the leading hash.
	white : float, optional
		Fraction of white mixed with the accent, between zero and one.
		Defaults to ``0.82``.

	Returns
	-------
	str
		Mixed color as a six-digit hexadecimal RGB string.
	"""
	return '#' + ''.join(f'{round(int(color[i:i+2],16)*(1-white)+255*white):02x}' for i in (1,3,5))


def color_variants(color: str) -> tuple[str, str, str]:
	"""Provide standard, light and dark versions of a palette color.

	Parameters
	----------
	color : str
		Six-digit hexadecimal RGB color including the leading hash.

	Returns
	-------
	tuple of str
		Original color, a 65 percent white mix and a 35 percent black mix.
	"""
	dark = '#'+''.join(f'{round(int(color[i:i+2],16)*.65):02x}' for i in (1,3,5))
	return color, tint(color,.65), dark


PALETTE = {'Black':'#000000', 'White':'#ffffff',
	**{name.title():color for name,color in TAB10.items()}, 'Parchment':'#f5efd9'}
PALETTE_VARIANTS = {name:color_variants(color) for name,color in PALETTE.items()}
