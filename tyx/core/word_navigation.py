"""Unicode word boundaries for source and plain-text editors."""
from __future__ import annotations
import unicodedata


def _word(character: str) -> bool:
	"""Classify a character for Unicode-aware word navigation.

	Parameters
	----------
	character : str
		Source character to classify or translate.

	Returns
	-------
	bool
		Whether the requested operation or condition succeeded.
	"""
	return character.isalnum() or character=='_' or unicodedata.category(character).startswith('M')


def word_offset(source: str, cursor: int, direction: int) -> int:
	"""Move to the previous or next word start across punctuation.

	Parameters
	----------
	source : str
		Canonical editor text.
	cursor : int
		Current Python character offset.
	direction : int
		Negative for the previous word, positive for the next word.

	Returns
	-------
	int
		Destination bounded by the document. Underscores and Unicode combining
		marks belong to words; punctuation and whitespace separate words.
	"""
	position=max(0,min(cursor,len(source)))
	if direction<0:
		while position and not _word(source[position-1]):position-=1
		while position and _word(source[position-1]):position-=1
	else:
		while position<len(source) and _word(source[position]):position+=1
		while position<len(source) and not _word(source[position]):position+=1
	return position
