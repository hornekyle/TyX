"""Index lossless ranges for caption-bearing trailing-content figures.

Lossless ranges for the caption-bearing, trailing-content figure
convention.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.source_types import Span


from dataclasses import dataclass
import re
from tyx.core.lexing import group_end, trivia_end, argument_spans, statement_end


def is_table_body(source: str) -> bool:
	"""Recognize a table following local setup declarations in a figure body.

	Parameters
	----------
	source : str
		The trailing content block's source, without its outer brackets.

	Returns
	-------
	bool
		Whether its first displayed object is a literal table call.
	"""
	position=trivia_end(source,0)
	while re.match(r'#(?:let|set|show)\b',source[position:]):
		end=statement_end(source,position)
		if end<=position:return False
		position=trivia_end(source,end)
	return re.match(r'#table\s*\(',source[position:]) is not None


@dataclass(frozen=True)
class Figure:
	"""A figure and its editable inner content ranges in the parent source.

	Parameters
	----------
	span : Span
		Full figure source range, including its literal label when present.
	caption : Span
		Caption content range, excluding its square brackets.
	body : Span
		Body content range, excluding its square brackets.
	label : Span or None
		Associated literal label range, if the element is labeled.
	arguments : Span
		Source range inside the figure argument parentheses.
	caption_argument : Span
		Original argument range containing the caption expression.
	caption_index : int
		Zero-based position of the caption in the original argument list.
	argument_parts : tuple of Span
		Original non-caption argument ranges, retained in source order.
	arguments_value : str
		Combined source of the non-caption arguments.
	"""

	span: Span
	caption: Span
	body: Span
	label: Span | None
	arguments: Span
	caption_argument: Span
	caption_index: int
	argument_parts: tuple[Span, ...]
	arguments_value: str

	def argument_offset(self, offset: int) -> int | None:
		"""Map an original source offset into the combined other-arguments field.

		Parameters
		----------
		offset : int
			Original source offset within a non-caption figure argument.

		Returns
		-------
		int or None
			Offset in the combined non-caption arguments, when the source
			offset belongs to them.
		"""
		position = 0
		for part in self.argument_parts:
			if part.start <= offset < part.end:
				return position + offset-part.start
			position += part.end-part.start
		return None


FIGURE = re.compile(r"#figure\b")
CAPTION = re.compile(r"caption\s*:")


def figure_at(source: str, start: int) -> Figure | None:
	"""Recognize a content-caption figure with arbitrary other arguments.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	start : int
		Inclusive Python character offset where scanning or editing begins.

	Returns
	-------
	Figure or None
		Recognized caption-bearing figure at the requested offset.
	"""
	from tyx.core.source_types import Span
	from tyx.core.lexing import LABEL
	match = FIGURE.match(source,start)
	if match is None:
		return None
	i = trivia_end(source, match.end())
	if i >= len(source) or source[i] != "(":
		return None
	end = group_end(source,i)
	if end is None:
		return None
	arguments = Span(i+1,end-1,'arguments')
	parts = argument_spans(source,arguments.start,arguments.end)
	captions = []
	for number,part in enumerate(parts):
		key = trivia_end(source,part.start)
		match = CAPTION.match(source,key,part.end)
		if match is None:
			continue
		value = trivia_end(source,match.end())
		stop = group_end(source,value) if value<part.end and source[value]=='[' else None
		if stop is None or trivia_end(source,stop)!=part.end:
			return None
		captions.append((number,part,Span(value+1,stop-1,'caption')))
	if len(captions)!=1:
		return None
	caption_index,caption_argument,caption = captions[0]
	# Remove the caption segment and exactly one adjacent comma. The remaining
	# pieces form a lossless, possibly discontiguous code field.
	if caption_index==0:
		other_start = min(arguments.end,caption_argument.end+1)
		other_parts: tuple[Span, ...] = (Span(other_start,arguments.end,'arguments'),)
	else:
		other_parts = (Span(arguments.start,caption_argument.start-1,'arguments'),
			Span(caption_argument.end,arguments.end,'arguments'))
	i = trivia_end(source,end)
	if i >= len(source) or source[i] != '[':
		return None
	body_start,body_end = i,group_end(source,i)
	if body_end is None:
		return None
	i = trivia_end(source,body_end)
	match = LABEL.match(source,i)
	label = Span(i,match.end(),'label',match[1]) if match else None
	return Figure(Span(start,label.end if label else body_end,'figure'),caption,
		Span(body_start+1,body_end-1,'body'),label,arguments,caption_argument,
		caption_index,other_parts,''.join(source[part.start:part.end] for part in other_parts))


def figure_arguments(source: str, figure: Figure, caption: str, arguments: str) -> str:
	"""Reassemble edited fields, retaining the caption's argument-list position.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	figure : Figure
		Indexed figure whose original argument and field ranges are
		retained.
	caption : str
		Staged caption source, without its outer content brackets.
	arguments : str
		Typst argument source, without surrounding parentheses.

	Returns
	-------
	str
		Reassembled argument-list interior with the caption in its original
		position.
	"""
	from tyx.core.commands import validate_arguments
	validate_arguments(arguments+"\n")
	# A final newline closes any trailing line comment before the generated ).
	value = arguments+'\n'
	parts = argument_spans(value,0,len(value))
	tail = ''
	if parts and trivia_end(value,parts[-1].start)==parts[-1].end:
		tail = value[parts.pop().start:]
	values = []
	for part in parts:
		start = trivia_end(value,part.start)
		if start>=part.end:
			raise ValueError('Remove empty arguments between commas.')
		if re.match(r'caption\s*:',value[start:part.end]):
			raise ValueError('Edit the caption in its own field, not in Other arguments.')
		values.append(value[part.start:part.end])
	caption_value = (source[figure.caption_argument.start:figure.caption.start]+caption+
		source[figure.caption.end:figure.caption_argument.end])
	values.insert(min(figure.caption_index,len(values)),caption_value)
	return ','.join(values)+tail


__all__ = ['Figure', 'argument_spans', 'figure_arguments', 'figure_at', 'is_table_body', 'group_end', 'trivia_end']
