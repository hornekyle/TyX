"""Bounded, token-based expansion of declarative TeX math macros."""
from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Mapping
import re
from tyx.core.lyx.math_translation.tokens import Cursor, MathError, Token, tokenize
from tyx.core.lyx.math_translation.symbols import ACCENTS, FONTS, FUNCTIONS


DEFINITIONS=frozenset(('\\newcommand','\\renewcommand','\\providecommand','\\DeclareRobustCommand','\\DeclareMathOperator','\\def','\\gdef'))
BUILTIN_MACROS=frozenset(ACCENTS)|frozenset(FONTS)|FUNCTIONS|frozenset('frac dfrac tfrac cfrac binom dbinom tbinom sqrt root genfrac operatorname left right middle text mbox overline underline overbrace underbrace alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega sum prod coprod int iint iiint oint infty partial nabla'.split())


@dataclass(frozen=True)
class MathMacro:
	"""A declarative replacement that never runs a TeX interpreter.

	Parameters
	----------
	name : str
		Control word without the leading backslash.
	parameters : int
		Number of positional arguments, from zero to nine.
	body : str
		Unexpanded TeX replacement.
	default : str or None, optional
		Default first optional argument, or no optional argument.
	operator : bool, optional
		Whether the body names a mathematical operator.
	limits : bool, optional
		Whether an operator places attachments as limits.
	"""
	name: str
	parameters: int
	body: str
	default: str | None = None
	operator: bool = False
	limits: bool = False


def literal(tokens: list[Token]) -> str:
	"""Recover a literal macro token sequence without expanding it.

	Parameters
	----------
	tokens : list[Token]
		Ordered lexical tokens to inspect or translate.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	return ''.join(token.value for token in tokens)


def definition(cursor: Cursor, macros: dict[str,MathMacro]) -> MathMacro:
	"""Parse a supported LaTeX math macro definition.

	Parameters
	----------
	cursor : Cursor
		Parser position or token cursor used to read source.
	macros : dict[str, MathMacro]
		Macros used by this operation.

	Returns
	-------
	MathMacro
		Value produced by the requested operation.
	"""
	command=cursor.take();starred=cursor.peek()=='*'
	if starred:cursor.take()
	name_tokens=cursor.group() if cursor.peek()=='{' else [cursor.take()]
	name=literal(name_tokens).strip()
	if not re.fullmatch(r'\\[A-Za-z]+',name):raise MathError('Macro names must be control words.',command.position,'unsupported-macro')
	name=name[1:];parameters=0;default=None
	if command.value in ('\\def','\\gdef'):
		while cursor.peek()!='{':
			cursor.expect('#');digit=cursor.take()
			if digit.value!=str(parameters+1) or parameters>=9:raise MathError('Delimited TeX macro parameters are not supported.',digit.position,'unsupported-macro')
			parameters+=1
	elif cursor.peek()=='[':
		count=literal(cursor.group('[',']')).strip()
		if not re.fullmatch('[0-9]',count):raise MathError('Expected a macro argument count from zero to nine.',command.position,'unsupported-macro')
		parameters=int(count)
		if cursor.peek()=='[':
			if parameters==0:raise MathError('An optional macro argument requires at least one parameter.',command.position,'unsupported-macro')
			default=literal(cursor.group('[',']'))
	body=literal(cursor.group())
	operator=command.value=='\\DeclareMathOperator'
	macro=MathMacro(name,parameters,body,default,operator,starred if operator else False)
	if command.value!='\\providecommand' or name not in macros and name not in BUILTIN_MACROS:macros[name]=macro
	if len(macros)>2048:raise MathError('Math macro limit exceeded.',command.position,'math-limit')
	return macro


def collect_macros(source: str, initial: Mapping[str,MathMacro] | None=None) -> tuple[tuple[MathMacro,...],tuple[MathError,...]]:
	"""Collect explicit math definitions while ignoring other preamble commands.

	Parameters
	----------
	source : str
		Preamble or native FormulaMacro payload.
	initial : mapping of str to MathMacro or None, optional
		Earlier definitions; copied before processing.

	Returns
	-------
	tuple
		Immutable definitions and declaration errors. No files or packages load.
	"""
	macros=dict(initial or {});errors: list[MathError]=[]
	try:cursor=Cursor(tokenize(source))
	except MathError as error:return tuple(macros.values()),(error,)
	depth=0
	while cursor.peek():
		if not depth and cursor.peek().startswith('\\if'):
			conditional_start=cursor.take();conditional=1
			while cursor.peek() and conditional:
				value=cursor.take().value
				if value.startswith('\\if'):conditional+=1
				elif value=='\\fi':conditional-=1
			errors.append(MathError('Conditional preamble definitions are not evaluated.',conditional_start.position,'unsupported-macro'))
			continue
		if cursor.peek() not in DEFINITIONS or depth:
			token=cursor.take()
			if token.value=='{':depth+=1
			elif token.value=='}':depth=max(0,depth-1)
			continue
		start=cursor.position
		try:definition(cursor,macros)
		except MathError as error:
			errors.append(error)
			cursor.position=max(cursor.position,start+1)
	return tuple(macros.values()),tuple(errors)


def expand(cursor: Cursor, macro: MathMacro, invocation: Token) -> list[Token]:
	"""Expand supported LaTeX math macros before expression translation.

	Parameters
	----------
	cursor : Cursor
		Parser position or token cursor used to read source.
	macro : MathMacro
		Macro used by this operation.
	invocation : Token
		Invocation used by this operation.

	Returns
	-------
	list[Token]
		Collected values in the order and structure defined by this
		operation.
	"""
	arguments: list[list[Token]]=[]
	if macro.default is not None:
		arguments.append(cursor.group('[',']') if cursor.peek()=='[' else tokenize(macro.default))
	while len(arguments)<macro.parameters:
		arguments.append(cursor.group() if cursor.peek()=='{' else [cursor.take()])
	body=tokenize(macro.body);result: list[Token]=[];position=0
	while position<len(body):
		token=body[position];position+=1
		if token.value=='#':
			if position>=len(body) or not body[position].value.isdigit():raise MathError('Invalid macro parameter reference.',invocation.position,'unsupported-macro')
			index=int(body[position].value)-1;position+=1
			if not 0<=index<len(arguments):raise MathError('Macro parameter reference exceeds argument count.',invocation.position,'unsupported-macro')
			result.extend(Token(item.value,invocation.position) for item in arguments[index])
		else:result.append(Token(token.value,invocation.position))
	return result
