"""Tokenize TeX math without interpreting or executing TeX commands."""
from __future__ import annotations
from dataclasses import dataclass
import re


COMMAND=re.compile(r'\\(?:[a-zA-Z]+|[^\r\n])')


@dataclass(frozen=True)
class Token:
	value: str
	position: int


class MathError(ValueError):
	def __init__(self, message: str, position: int=0, code: str='unsupported-math') -> None:
		"""Create a positioned math-translation error.

		Parameters
		----------
		message : str
			User-facing or diagnostic message for the operation.
		position : int, optional
			Position at which the operation applies.
		code : str, optional
			Diagnostic category identifying the translation failure.
		"""
		super().__init__(message)
		self.position=position
		self.code=code


def tokenize(source: str) -> list[Token]:
	"""Split LaTeX math source into commands, groups and literal tokens.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.

	Returns
	-------
	list[Token]
		LaTeX tokens with the information needed by the math parser.
	"""
	result: list[Token]=[];position=0
	while position<len(source):
		character=source[position]
		if character=='%':
			end=source.find('\n',position)
			position=len(source) if end<0 else end
		elif character=='\\':
			match=COMMAND.match(source,position)
			if match is None:raise MathError('Incomplete TeX command.',position,'malformed-math')
			value=match[0];result.append(Token(value,position));position+=len(value)
		else:
			result.append(Token(character,position));position+=1
		if len(result)>100_000:raise MathError('Math token limit exceeded.',position,'math-limit')
	return result


class Cursor:
	def __init__(self, tokens: list[Token]) -> None:
		"""Initialize the cursor.

		Parameters
		----------
		tokens : list[Token]
			Ordered lexical tokens to inspect or translate.
		"""
		self.tokens=tokens
		self.position=0

	def skip(self) -> None:
		"""Advance past ignorable tokens in the math token stream."""
		while self.position<len(self.tokens) and self.tokens[self.position].value.isspace():self.position+=1

	def peek(self) -> str:
		"""Inspect the next math token without consuming it.

		Returns
		-------
		str
			Next token without advancing, or the cursor end-of-input value.
		"""
		self.skip()
		return self.tokens[self.position].value if self.position<len(self.tokens) else ''

	def take(self) -> Token:
		"""Consume and return the next math token.

		Returns
		-------
		Token
			Next token with the cursor advanced past it.
		"""
		self.skip()
		if self.position>=len(self.tokens):raise MathError('Missing math argument.',self.tokens[-1].position if self.tokens else 0,'malformed-math')
		token=self.tokens[self.position];self.position+=1
		return token

	def expect(self, value: str) -> None:
		"""Consume the required math token or report a translation error.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.
		"""
		token=self.take()
		if token.value!=value:raise MathError(f'Expected {value!r}, found {token.value!r}.',token.position,'malformed-math')

	def group(self, opening: str='{', closing: str='}') -> list[Token]:
		"""Read a balanced group from the LaTeX math token stream.

		Parameters
		----------
		opening : str, optional
			Opening delimiter or beginning of the source construct.
		closing : str, optional
			Closing delimiter or end of the source construct.

		Returns
		-------
		list[Token]
			Collected values in the order and structure defined by this
			operation.
		"""
		self.expect(opening)
		start=self.position;depth=1;braces=0
		while self.position<len(self.tokens):
			value=self.tokens[self.position].value;self.position+=1
			if opening=='[':
				if value=='{':braces+=1
				elif value=='}':braces=max(0,braces-1)
				if braces or value=='}':continue
			if value==opening:depth+=1
			elif value==closing:
				depth-=1
				if not depth:return self.tokens[start:self.position-1]
		raise MathError(f'Missing {closing!r}.',self.tokens[start-1].position,'malformed-math')
