"""Validated character pairs for surrounding selected text."""
from __future__ import annotations

LEGACY_BRACKET_PAIRS=('()', '[]', '{}', '\"\"', "''")
DEFAULT_BRACKET_PAIRS=(*LEGACY_BRACKET_PAIRS, '__', '**')


def validate_bracket_pairs(value: object) -> tuple[str,...]:
	"""Validate ordered, two-character pairs with unique opening characters.

	Parameters
	----------
	value : object
		List or tuple of two-character strings. An empty sequence disables wrapping.

	Returns
	-------
	tuple of str
		Pairs in user order, suitable for persistence.

	Raises
	------
	ValueError
		A pair is malformed or its opening character is ambiguous.
	"""
	if not isinstance(value,(list,tuple)):raise ValueError('Enter one two-character bracket pair per line.')
	pairs: list[str]=[];openings: set[str]=set()
	for pair in value:
		if not isinstance(pair,str) or len(pair)!=2 or any(character.isspace() or not character.isprintable() for character in pair):
			raise ValueError('Each bracket pair must contain two printable, non-space characters.')
		if pair[0] in openings:raise ValueError('Each opening character may have only one closing character.')
		openings.add(pair[0]);pairs.append(pair)
	return tuple(pairs)
