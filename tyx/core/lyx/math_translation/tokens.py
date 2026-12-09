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
		super().__init__(message)
		self.position=position
		self.code=code


def tokenize(source: str) -> list[Token]:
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
		self.tokens=tokens
		self.position=0

	def skip(self) -> None:
		while self.position<len(self.tokens) and self.tokens[self.position].value.isspace():self.position+=1

	def peek(self) -> str:
		self.skip()
		return self.tokens[self.position].value if self.position<len(self.tokens) else ''

	def take(self) -> Token:
		self.skip()
		if self.position>=len(self.tokens):raise MathError('Missing math argument.',self.tokens[-1].position if self.tokens else 0,'malformed-math')
		token=self.tokens[self.position];self.position+=1
		return token

	def expect(self, value: str) -> None:
		token=self.take()
		if token.value!=value:raise MathError(f'Expected {value!r}, found {token.value!r}.',token.position,'malformed-math')

	def group(self, opening: str='{', closing: str='}') -> list[Token]:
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
