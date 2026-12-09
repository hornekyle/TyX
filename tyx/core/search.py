"""Find literal/regex matches with explicit C-style escape decoding.

Literal/regex search and explicit C-style escape decoding without source
edits.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from bisect import bisect_right


def decode_escapes(text: str) -> str:
	"""Decode common C escapes without corrupting literal Unicode text.

	Unknown escapes remain literal, allowing Typst source and regex syntax to
	be searched. Hex escapes use two digits; Unicode uses four/eight digits.

	Parameters
	----------
	text : str
		Text to inspect or transform, without changing the caller's buffer.

	Returns
	-------
	str
		Unicode-preserving text with supported C-style escapes decoded.
	"""
	simple={'n':'\n','r':'\r','t':'\t','a':'\a','b':'\b','f':'\f','v':'\v','\\':'\\',"'":"'",'"':'"','?':'?'}
	result=[];i=0
	while i<len(text):
		if text[i]!='\\' or i+1==len(text): result.append(text[i]);i+=1;continue
		escape=text[i+1]
		if escape in simple: result.append(simple[escape]);i+=2
		elif escape in '01234567':
			match=re.match(r'[0-7]{1,3}',text[i+1:])
			assert match is not None
			result.append(chr(int(match[0],8)));i+=1+match.end()
		elif escape in 'xuU':
			count={'x':2,'u':4,'U':8}[escape]
			value=text[i+2:i+2+count]
			if len(value)!=count or not re.fullmatch('[0-9a-fA-F]+',value): raise ValueError(f'Invalid \\{escape} escape.')
			try:
				codepoint=int(value,16)
				if 0xD800<=codepoint<=0xDFFF: raise ValueError('Unicode surrogate is not a character.')
				result.append(chr(codepoint))
			except ValueError: raise ValueError('Unicode escape is outside the valid range.') from None
			i+=2+count
		else: result.append(text[i:i+2]);i+=2
	return ''.join(result)


@dataclass
class SearchMatch:
	start: int
	end: int
	line: int
	column: int
	context: str
	match: re.Match[str]
	checked: bool = True


def find_matches(source: str,query: str,*,case_sensitive: bool=False,whole_word: bool=False,regex: bool=False,escapes: bool=False,scope: tuple[int, int] | None=None) -> list[SearchMatch]:
	"""Find source-text matches using the requested search options.

	Parameters
	----------
	source : str
		Source text or source resource consumed by the operation.
	query : str
		Query used by this operation.
	case_sensitive : bool, optional
		Whether to enable case sensitive for this operation.
	whole_word : bool, optional
		Whether to enable whole word for this operation.
	regex : bool, optional
		Whether to enable regex for this operation.
	escapes : bool, optional
		Whether to enable escapes for this operation.
	scope : tuple[int, int] | None, optional
		Scope used by this operation.

	Returns
	-------
	list[SearchMatch]
		Matching source intervals with their captured search groups.
	"""
	query=decode_escapes(query) if escapes else query
	if not query: raise ValueError('Enter text to find.')
	pattern=query if regex else re.escape(query)
	if whole_word: pattern=r'(?<!\w)(?:'+pattern+r')(?!\w)'
	try: expression=re.compile(pattern,0 if case_sensitive else re.IGNORECASE)
	except (re.error, OverflowError, RecursionError) as error: raise ValueError(f'Invalid regular expression: {error}') from None
	start,end=scope or (0,len(source))
	if not 0<=start<=end<=len(source): raise ValueError('The selected range is no longer valid.')
	results=[]
	line_starts=[0]+[i+1 for i,char in enumerate(source) if char=="\n"]
	# Search a slice so regex look-arounds cannot match text outside a selection.
	for match in expression.finditer(source[start:end]):
		a,b=start+match.start(),start+match.end()
		line=bisect_right(line_starts,a)
		line_start=line_starts[line-1]
		line_end=source.find('\n',b)
		context=source[line_start:min(line_start+180,len(source) if line_end<0 else line_end)].replace('\n',r' \n ')
		results.append(SearchMatch(a,b,line,a-line_start+1,context[:180],match))
	return results


def replacement_edits(matches: list[SearchMatch],replacement: str,*,escapes: bool=False,regex: bool=False) -> list[tuple[int, int, str]]:
	"""Build replacement edits for the selected source-text matches.

	Parameters
	----------
	matches : list[SearchMatch]
		Matches used by this operation.
	replacement : str
		Text or edits that replace matching source content.
	escapes : bool, optional
		Whether to enable escapes for this operation.
	regex : bool, optional
		Whether to enable regex for this operation.

	Returns
	-------
	list[tuple[int, int, str]]
		Replacement source intervals and their substituted text.
	"""
	value=decode_escapes(replacement) if escapes else replacement
	try:
		return [(item.start,item.end,item.match.expand(value) if regex else value) for item in matches if item.checked]
	except (re.error,IndexError) as error: raise ValueError(f'Invalid replacement: {error}') from None
