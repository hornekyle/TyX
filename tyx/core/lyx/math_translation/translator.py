"""Translate structured TeX mathematics into native Unicode-first Typst."""
from __future__ import annotations
from collections.abc import Callable, Mapping
from dataclasses import dataclass
import json
import re
import unicodedata
from tyx.core.lyx.model import Diagnostic
from tyx.core.lexing import valid_label_name
from tyx.core.lyx.math_translation.macros import DEFINITIONS, MathMacro, definition, expand, literal
from tyx.core.lyx.math_translation.symbols import ACCENTS, ALIGN_ENVIRONMENTS, DELIMITERS, FONTS, FUNCTIONS, FUNCTION_ALIASES, MATRIX_DELIMITERS, SPACING, STYLES, symbols, unicode_font
from tyx.core.lyx.math_translation.tokens import Cursor, MathError, Token, tokenize


EQUATION_SETTINGS=frozenset(('tag','notag','nonumber','displaybreak','allowdisplaybreaks','raisetag','setcounter','addtocounter','setlength','addtolength','numberwithin','eqno','leqno','lyxlock','lyxunlock','protect'))


@dataclass(frozen=True)
class MathTranslation:
	"""Native math output with explicit failure and macro context.

	Parameters
	----------
	code : str
		Complete Typst markup, or empty when translation is incomplete.
	body : str
		Translated math-mode contents, without dollar delimiters.
	display : bool
		Whether the source requests a block equation.
	diagnostics : tuple of Diagnostic
		Findings with one-based lines relative to the supplied TeX source.
	macros : tuple of MathMacro
		Definitions available after successful translation.
	"""
	code: str
	body: str
	display: bool
	diagnostics: tuple[Diagnostic,...]
	macros: tuple[MathMacro,...]

	@property
	def complete(self) -> bool:
		"""Report whether the formula was translated without unsupported parts.

		Returns
		-------
		bool
			Whether the formula was translated without unsupported parts.
		"""
		return not any(item.severity=='error' for item in self.diagnostics)


@dataclass(frozen=True)
class _Atom:
	code: str
	kind: str = 'ordinary'


@dataclass(frozen=True)
class _Row:
	body: str
	labels: tuple[str,...]


def _quote(value: str) -> str:
	"""Quote literal text for a Typst math expression.

	Parameters
	----------
	value : str
		Value to validate, assign or convert.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	return json.dumps(value,ensure_ascii=False)


def _text(tokens: list[Token]) -> str:
	"""Translate literal text embedded in a LaTeX math formula.

	Parameters
	----------
	tokens : list[Token]
		Ordered lexical tokens to inspect or translate.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	parts=[];position=0
	while position<len(tokens):
		token=tokens[position];position+=1
		if token.value in ('{','}'):continue
		if token.value=='~':parts.append('\u00a0')
		elif token.value.startswith('\\'):
			name=token.value[1:]
			if name in ('%','&','_','#','$','{','}',' ','textbackslash','textasciitilde','textasciicircum'):
				parts.append({'textbackslash':'\\','textasciitilde':'~','textasciicircum':'^'}.get(name,name))
			elif name in symbols():parts.append(symbols()[name])
			else:raise MathError(f'Unsupported command {token.value} in math text.',token.position)
		elif token.value=='$':raise MathError('Nested math inside a text command requires manual review.',token.position)
		else:parts.append(token.value)
	return ''.join(parts)


def _script(body: str) -> str:
	"""Format a subscript or superscript operand for Typst math.

	Parameters
	----------
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	return body if len(body)==1 and (body.isalnum() or unicodedata.category(body).startswith('S')) else '('+body+')'


def _delimiter_code(value: str) -> str:
	"""Translate a LaTeX delimiter into its Typst math spelling.

	Parameters
	----------
	value : str
		Value to validate, assign or convert.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	return value if not value or value.startswith('\\') else '\\'+value


class _Parser(Cursor):
	def __init__(self, source: str, macros: Mapping[str,MathMacro]) -> None:
		"""Initialize the parser.

		Parameters
		----------
		source : str
			LyX or LaTeX source being parsed or translated.
		macros : Mapping[str, MathMacro]
			Macros used by this operation.
		"""
		super().__init__(tokenize(source))
		self.macros=dict(macros)
		self.global_macros: dict[str,MathMacro]={}
		self.depth=0
		self.expansions=0
		self.expanded_tokens=0
		self.labels: list[str]=[]
		self.rows: list[_Row]=[]
		self.top_environment=''
		self.notes: list[Diagnostic]=[]
		self.source=source

	def error(self, message: str, code: str='unsupported-math') -> MathError:
		"""Build a math-translation error at the current parse position.

		Parameters
		----------
		message : str
			User-facing or diagnostic message for the operation.
		code : str, optional
			Source code to inspect, translate or render.

		Returns
		-------
		MathError
			Value produced by the requested operation.
		"""
		self.skip()
		position=self.tokens[self.position].position if self.position<len(self.tokens) else len(self.source)
		return MathError(message,position,code)

	def math_text(self, tokens: list[Token]) -> str:
		"""Translate text commands containing prose and nested math.

		Parameters
		----------
		tokens : list[Token]
			Ordered lexical tokens to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		rich=any(token.value in ('$','\\textbf','\\textit','\\emph','\\ensuremath') for token in tokens)
		if not rich:return _quote(_text(tokens))
		def markup(value: str) -> str:
			"""Return the markup for the math text.

			Parameters
			----------
			value : str
				Value to validate, assign or convert.

			Returns
			-------
			str
				The markup for the math text.
			"""
			return re.sub(r'([\\#*$\[\]<>_`@=+\-/])',r'\\\1',value)
		def nested_math(items: list[Token]) -> str:
			"""Return the nested math for the math text.

			Parameters
			----------
			items : list[Token]
				Items to visit, display or collect.

			Returns
			-------
			str
				The nested math for the math text.
			"""
			nested=_Parser('',self.macros);nested.tokens=items;nested.source=self.source
			nested.expansions=self.expansions;nested.expanded_tokens=self.expanded_tokens
			body=nested.sequence();self.expansions=nested.expansions;self.expanded_tokens=nested.expanded_tokens
			return '$'+body+'$'
		def contents(items: list[Token]) -> str:
			"""Return the contents for the math text.

			Parameters
			----------
			items : list[Token]
				Items to visit, display or collect.

			Returns
			-------
			str
				The contents for the math text.
			"""
			cursor=Cursor(items);parts=[]
			while cursor.position<len(items):
				token=items[cursor.position];cursor.position+=1
				if token.value=='$':
					start=cursor.position
					while cursor.position<len(items) and items[cursor.position].value!='$':cursor.position+=1
					if cursor.position==len(items):raise MathError('Unclosed nested math in text.',token.position,'malformed-math')
					parts.append(nested_math(items[start:cursor.position]));cursor.position+=1
				elif token.value in ('\\textbf','\\textit','\\emph'):
					body=contents(cursor.group());marker='*' if token.value=='\\textbf' else '_'
					parts.append(marker+body+marker)
				elif token.value=='\\ensuremath':parts.append(nested_math(cursor.group()))
				elif token.value=='{':
					cursor.position-=1;parts.append(contents(cursor.group()))
				else:parts.append(markup(_text([token])))
			return ''.join(parts)
		return '#text['+contents(tokens)+']'

	def argument(self) -> str:
		"""Parse a required argument to a LaTeX math command.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if self.peek()=='{':
			self.take();result=self.scoped_group();return result or '""'
		return self.atom(single=True).code or '""'

	def scoped_group(self) -> str:
		"""Translate a math group with its local formatting scope.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		before=dict(self.macros)
		try:
			result=self.sequence(frozenset(('}',)));self.expect('}');return result
		finally:
			self.macros=before;self.macros.update(self.global_macros)

	def optional(self) -> str | None:
		"""Read an optional bracketed math argument when present.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		if self.peek()!='[':return None
		self.take();result=self.sequence(frozenset((']',)));self.expect(']');return result

	def sequence(self, stops: frozenset[str]=frozenset(), *, allow_infix: bool=True) -> str:
		"""Translate consecutive math atoms up to the closing delimiter.

		Parameters
		----------
		stops : frozenset[str], optional
			Stops used by this operation.
		allow_infix : bool, optional
			Whether to enable allow infix for this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.depth+=1
		if self.depth>100:raise self.error('Math nesting limit exceeded.','math-limit')
		parts: list[str]=[]
		try:
			while (value:=self.peek()) and value not in stops:
				if value in ('\\over','\\atop','\\choose','\\brace','\\brack'):
					if not allow_infix:raise self.error('Ambiguous repeated infix fraction.','malformed-math')
					command=self.take().value
					if not parts:raise self.error('Missing numerator before '+command,'malformed-math')
					numerator=' '.join(parts);denominator=self.sequence(stops,allow_infix=False)
					if not denominator:raise self.error('Missing denominator after '+command,'malformed-math')
					if command=='\\over':return f'frac({numerator}, {denominator})'
					if command=='\\choose':return f'binom({numerator}, {denominator})'
					stack=f'vec(delim: #none, {numerator}, {denominator})'
					return 'lr('+('\\{' if command=='\\brace' else '[')+stack+('\\}' if command=='\\brace' else ']')+')' if command!='\\atop' else stack
				if value.startswith('\\') and value[1:] in STYLES:
					self.take();continue
				if value in ('\\rm','\\bf','\\it','\\sf','\\tt','\\cal','\\mit'):
					style={'\\rm':'upright','\\bf':'bold','\\it':'italic','\\sf':'sans','\\tt':'mono','\\cal':'cal','\\mit':'italic'}[self.take().value]
					parts.append(style+'('+self.sequence(stops)+')');break
				atom=self.atom()
				if not atom.code:continue
				parts.append(self.postfix(atom))
				if sum(map(len,parts[-1:]))>1_000_000:raise self.error('Math output limit exceeded.','math-limit')
			return ' '.join(parts)
		finally:self.depth-=1

	def postfix(self, atom: _Atom) -> str:
		"""Attach following scripts and modifiers to a translated math atom.

		Parameters
		----------
		atom : _Atom
			Atom used by this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		lower: str | None=None;upper: str | None=None;base=atom.code
		while True:
			setting=self.peek()[1:] if self.peek().startswith('\\') else ''
			if setting in STYLES:self.take();continue
			if setting in EQUATION_SETTINGS and setting not in self.macros:self.atom();continue
			if self.peek() not in ('_','^',"'",'\\limits','\\nolimits','\\displaylimits'):break
			value=self.take().value
			if value in ('\\limits','\\nolimits','\\displaylimits'):
				base=('scripts' if value=='\\nolimits' else 'limits')+'('+base+(', inline: #false' if value=='\\displaylimits' else '')+')'
			elif value=="'":
				prime='′'
				while self.peek()=="'":self.take();prime+='′'
				if upper is not None:raise self.error('Repeated superscript.','malformed-math')
				upper=prime
			elif value=='_':
				if lower is not None:raise self.error('Repeated subscript.','malformed-math')
				lower=self.argument()
			else:
				if upper is not None:raise self.error('Repeated superscript.','malformed-math')
				upper=self.argument()
		if atom.kind in ('underbrace','overbrace','underbracket','overbracket','underparen','overparen'):
			annotation=lower if atom.kind.startswith('under') else upper
			if annotation is not None:
				base=base[:-1]+', '+annotation+')'
				if atom.kind.startswith('under'):lower=None
				else:upper=None
		if lower is None and upper is None:return base
		if atom.kind=='group':
			return 'attach('+base+(', b: '+lower if lower is not None else '')+(', t: '+upper if upper is not None else '')+')'
		return base+('_'+_script(lower) if lower is not None else '')+('^'+_script(upper) if upper is not None else '')

	def delimiter(self) -> str:
		"""Read and translate a LaTeX math delimiter.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		token=self.take();name=token.value[1:] if token.value.startswith('\\') else token.value
		if name=='.':return ''
		if token.value.startswith('\\'):
			if name in DELIMITERS:return DELIMITERS[name]
			if name in symbols():return symbols()[name]
		if name in '()[]|/':return name
		raise MathError('Unsupported math delimiter '+token.value,token.position)

	def atom(self, *, single: bool=False) -> _Atom:
		"""Translate one LaTeX math token or grouped expression.

		Parameters
		----------
		single : bool, optional
			Whether to enable single for this operation.

		Returns
		-------
		_Atom
			Value produced by the requested operation.
		"""
		token=self.take();value=token.value
		if value=='{':
			return _Atom(self.scoped_group() or '""','group')
		if value in ('}','_','^','&','$','#'):
			raise MathError('Unexpected math token '+repr(value),token.position,'malformed-math')
		if not value.startswith('\\'):
			if value.isdigit() and not single:
				# TeX scripts consume one token; ordinary numeric runs stay numbers.
				decimal=False
				while self.position<len(self.tokens) and (self.tokens[self.position].value.isdigit() or not decimal and self.tokens[self.position].value=='.' and self.position+1<len(self.tokens) and self.tokens[self.position+1].value.isdigit()):
					decimal=decimal or self.tokens[self.position].value=='.'
					value+=self.tokens[self.position].value;self.position+=1
			if value in '()[]':return _Atom('\\'+value)
			if value in ',;:':return _Atom('class("punctuation", '+_quote(value)+')')
			if value in '."':return _Atom(_quote(value))
			if value=='~':return _Atom('#h(0.33333em)')
			if value=='/':return _Atom('∕')
			if value=='*':return _Atom('∗')
			if value=='!':return _Atom('!')
			if value=='`':return _Atom(_quote('`'))
			return _Atom(value)
		name=value[1:]
		if value in DEFINITIONS:
			self.position-=1;declared=definition(self,self.macros)
			if value=='\\gdef':self.global_macros[declared.name]=declared
			return _Atom('')
		if name in self.macros:
			macro=self.macros[name]
			if macro.operator:return _Atom('op('+_quote(_text(tokenize(macro.body)))+(', limits: #true' if macro.limits else '')+')')
			self.expansions+=1
			if self.expansions>1000:raise MathError('Recursive or excessive math macro expansion.',token.position,'math-limit')
			expanded=expand(self,macro,token);self.expanded_tokens+=len(expanded)
			if self.expanded_tokens>100_000:raise MathError('Expanded math token limit exceeded.',token.position,'math-limit')
			self.tokens[self.position:self.position]=expanded
			if not expanded:return _Atom('')
			if single and macro.parameters==0:
				# TeX treats a zero-argument replacement as the complete argument.
				self.position+=len(expanded)
				nested=_Parser('',self.macros);nested.tokens=expanded
				nested.expansions=self.expansions;nested.expanded_tokens=self.expanded_tokens
				body=nested.sequence();self.expansions=nested.expansions;self.expanded_tokens=nested.expanded_tokens
				return _Atom(body,'group')
			return self.atom(single=single)
		if name == 'begin':return self.environment()
		handler = _ATOM_HANDLERS.get(name)
		if handler is not None:return handler(self, name, token)
		if name in symbols():
			symbol=symbols()[name]
			if symbol in '()[]⟨⟩⌊⌋⌈⌉√∛∜':symbol=_delimiter_code(symbol)
			elif symbol=='.':symbol='"."'
			return _Atom(symbol)
		raise MathError('Unsupported TeX math command '+value+'. Original equation retained.',token.position)

	def _atom_fraction(self, name: str, token: Token) -> _Atom:
		"""Translate fractions and roots.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		value = token.value
		if name in ('frac','dfrac','tfrac','cfrac','binom','dbinom','tbinom'):
			if name=='cfrac' and self.peek()=='[':
				alignment=literal(self.group('[',']')).strip()
				if alignment not in ('l','r'):raise self.error('Unsupported continued-fraction alignment.')
				self.notes.append(Diagnostic('info','math-layout',1,'Continued-fraction numerator alignment uses native centering.'))
			first=self.argument();second=self.argument();function='binom' if 'binom' in name else 'frac'
			result=f'{function}({first}, {second})'
			if name.startswith('d'):result='display('+result+')'
			elif name.startswith('t'):result='inline('+result+')'
			return _Atom(result)
		if name=='sqrt':
			degree=self.optional();body=self.argument();return _Atom('sqrt('+body+')' if degree is None else 'root('+degree+', '+body+')')
		if name=='root':
			degree=self.sequence(frozenset(('\\of',)));self.expect('\\of');return _Atom('root('+degree+', '+self.argument()+')')
		if name=='genfrac':
			left=literal(self.group()).strip();right=literal(self.group()).strip();stroke=literal(self.group()).strip();style=literal(self.group()).strip()
			first=self.argument();second=self.argument()
			if stroke not in ('','0pt','0'):raise MathError('Nonstandard fraction rule thickness requires review.',token.position)
			if style not in ('','0','1','2','3'):raise MathError('Unknown generalized-fraction style.',token.position)
			body=f'frac({first}, {second})' if not stroke else f'vec(delim: #none, {first}, {second})'
			if left or right:
				def delim(value: str) -> str:
					"""Return the delim for the atom.

					Parameters
					----------
					value : str
						Value to validate, assign or convert.

					Returns
					-------
					str
						The delim for the atom.
					"""
					if value in ('','.'):return ''
					return _delimiter_code(_Parser(value,self.macros).delimiter())
				body='lr('+delim(left)+' '+body+' '+delim(right)+')'
			if style:body=('display','inline','script','sscript')[int(style)]+'('+body+')'
			return _Atom(body)
		raise AssertionError('Unregistered math command: '+name)

	def _atom_styled(self, name: str, token: Token) -> _Atom:
		"""Translate math fonts, text, operators and accents.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		if name in FONTS:
			body=self.argument();styled=unicode_font(name,body)
			if name=='mathsfit':return _Atom('italic(sans('+body+'))')
			return _Atom(styled or FONTS[name]+'('+body+')','group' if styled and len(body)>1 else 'ordinary')
		if name in ('text','textrm','textnormal','mbox','textup','textbf','textit','textsf','texttt'):
			body=self.math_text(self.group())
			text_style={'textbf':'bold','textit':'italic','textsf':'sans','texttt':'mono'}.get(name)
			return _Atom(text_style+'('+body+')' if text_style else body)
		if name=='operatorname':
			starred=self.peek()=='*'
			if starred:self.take()
			return _Atom('op('+_quote(_text(self.group()))+(', limits: #true' if starred else '')+')')
		if name in ('mathop','mathrel','mathbin','mathord','mathopen','mathclose','mathpunct','mathinner'):
			body=self.argument()
			if name=='mathop':return _Atom('op('+body+', limits: #true)')
			kind={'mathrel':'relation','mathbin':'binary','mathord':'normal','mathopen':'opening','mathclose':'closing','mathpunct':'punctuation','mathinner':'normal'}[name]
			return _Atom('class('+_quote(kind)+', '+body+')')
		if name in FUNCTIONS:return _Atom(FUNCTION_ALIASES.get(name,name))
		if name in ACCENTS:return _Atom('accent('+self.argument()+', '+_quote(ACCENTS[name])+')')
		if name in ('overline','underline','overbrace','underbrace','overbracket','underbracket','overparen','underparen'):
			return _Atom(name+'('+self.argument()+')',name)
		raise AssertionError('Unregistered math command: '+name)

	def _atom_decorated(self, name: str, token: Token) -> _Atom:
		"""Translate attachments, brackets and visual decorations.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		if name in ('overset','underset','stackrel'):
			annotation=self.argument();body=self.argument();result='attach('+body+(', b: ' if name=='underset' else ', t: ')+annotation+')'
			return _Atom('class("relation", '+result+')' if name=='stackrel' else result)
		if name=='prescript':
			top=self.argument();bottom=self.argument();body=self.argument()
			return _Atom('attach('+body+', tl: '+(top or '""')+', bl: '+(bottom or '""')+')')
		if name in ('abs','norm','bra','ket','braket'):
			if self.peek()=='*':self.take()
			body=self.argument()
			if name in ('abs','norm'):return _Atom(name+'('+body+')')
			return _Atom('lr('+('\\|' if name=='ket' else '\\⟨')+' '+body+' '+('\\|' if name=='bra' else '\\⟩')+')')
		if name in ('xrightarrow','xleftarrow'):
			optional_bottom=self.optional();top=self.argument();arrow='→' if name=='xrightarrow' else '←'
			return _Atom('attach(stretch('+arrow+'), t: '+top+(', b: '+optional_bottom if optional_bottom is not None else '')+')')
		if name=='not':
			body=self.argument();combined=unicodedata.normalize('NFC',body+'\u0338')
			return _Atom(combined if len(combined)==1 else 'cancel('+body+')')
		if name in ('cancel','bcancel','xcancel'):
			body=self.argument();return _Atom('cancel('+body+(', inverted: #true' if name=='bcancel' else ', cross: #true' if name=='xcancel' else '')+')')
		if name in ('phantom','hphantom','vphantom'):
			body=self.argument()
			# A hidden box retains the required dimensions; hide has no math alias.
			if name=='phantom':return _Atom('#hide[$'+body+'$]')
			return _Atom('#box('+('height: 0pt, ' if name=='hphantom' else 'width: 0pt, ')+')[#hide[$'+body+'$]]')
		if name=='boxed':return _Atom('#box(stroke: 0.5pt, inset: 3pt)[$display('+self.argument()+')$]')
		if name=='textcolor':
			color=_text(self.group()).strip()
			if not re.fullmatch(r'(?:black|white|red|green|blue|yellow|orange|purple|gray|grey|cyan|magenta|#[0-9A-Fa-f]{6})',color):raise MathError('Unsupported math color specification.',token.position)
			fill='rgb('+_quote(color)+')' if color.startswith('#') else 'gray' if color=='grey' else color
			return _Atom('#text(fill: '+fill+')[$'+self.argument()+'$]')
		raise AssertionError('Unregistered math command: '+name)

	def _atom_spacing(self, name: str, token: Token) -> _Atom:
		"""Translate explicit and named math spacing.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		if name in SPACING:return _Atom('#h('+SPACING[name]+')')
		if name in ('hspace','kern','mkern','hskip','mskip'):
			if name=='hspace':raw=literal(self.group())
			else:
				match=re.match(r'\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:em|ex|pt|cm|mm|in|mu)',literal(self.tokens[self.position:]))
				if match is None:raise MathError('Unsupported TeX math spacing dimension.',token.position)
				raw=match[0];self.position+=len(raw)
			match=re.fullmatch(r'\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))(em|ex|pt|cm|mm|in|mu)\s*',raw)
			if match is None:raise MathError('Unsupported TeX math spacing dimension.',token.position)
			length=f'{float(match[1])/18:g}em' if match[2]=='mu' else match[1]+match[2]
			return _Atom('#h('+length+')')
		raise AssertionError('Unregistered math command: '+name)

	def _atom_delimiter(self, name: str, token: Token) -> _Atom:
		"""Translate paired and sized delimiters.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		if name=='left':
			left=_delimiter_code(self.delimiter());body=self.sequence(frozenset(('\\right',)));self.expect('\\right');right=_delimiter_code(self.delimiter())
			return _Atom('lr('+left+' '+body+' '+right+')')
		if name=='middle':return _Atom('mid('+_delimiter_code(self.delimiter())+')')
		if name in ('big','Big','bigg','Bigg','bigl','bigr','bigm','Bigl','Bigr','Bigm','biggl','biggr','biggm','Biggl','Biggr','Biggm'):
			delimiter=_delimiter_code(self.delimiter());size={'big':'1.2','Big':'1.8','bigg':'2.4','Bigg':'3'}[name.rstrip('lrm')]
			return _Atom('lr('+delimiter+', size: #'+size+'em)')
		raise AssertionError('Unregistered math command: '+name)

	def _atom_reference(self, name: str, token: Token) -> _Atom:
		"""Translate math labels and native references.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		if name in ('label','ref','eqref','pageref'):
			label=literal(self.group()).strip()
			if not valid_label_name(label):raise MathError('Label cannot be represented as a Typst label.',token.position)
			if name=='label':self.labels.append(label);return _Atom('')
			return _Atom('#[@'+label+']')
		raise AssertionError('Unregistered math command: '+name)

	def _atom_equation_setting(self, name: str, token: Token) -> _Atom:
		"""Consume equation settings while preserving their content rules.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		value = token.value
		if name in ('tag','notag','nonumber'):
			if name=='tag':
				if self.peek()=='*':self.take()
				self.group()  # Discard tag content without interpreting its TeX.
			return _Atom('')
		if name in ('displaybreak','allowdisplaybreaks'):
			if self.peek()=='[':self.group('[',']')
			return _Atom('')
		if name in ('raisetag','setcounter','addtocounter','setlength','addtolength','numberwithin'):
			self.group()
			if name!='raisetag':self.group()
			return _Atom('')
		if name in ('shoveleft','shoveright'):
			return _Atom(self.argument(),'group')
		if name in ('eqno','leqno'):
			# Plain TeX numbering consumes the rest of this equation/row.
			depth=0
			while self.peek():
				if depth==0 and self.peek() in ('\\end','\\\\','}'):break
				if depth==0 and self.peek()=='\\label':self.atom();continue
				value=self.take().value
				if value=='{':depth+=1
				elif value=='}':depth-=1
			return _Atom('')
		if name in ('lyxlock','lyxunlock','protect'):return _Atom('')
		raise AssertionError('Unregistered math command: '+name)

	def _atom_special(self, name: str, token: Token) -> _Atom:
		"""Translate remaining structural and escaped math commands.

		Parameters
		----------
		name : str
			LaTeX command without its leading backslash.
		token : Token
			Original token used for source-position diagnostics.

		Returns
		-------
		_Atom
			Translated command and its math classification.
		"""
		value = token.value
		if name in ('pmod','pod'):
			body=self.argument();return _Atom('lr(('+('op("mod") ' if name=='pmod' else '')+body+'))')
		if name=='substack':
			self.expect('{');rows=[]
			while True:
				rows.append(self.sequence(frozenset(('\\\\','}'))))
				if self.peek()=='}':self.take();break
				self.expect('\\\\')
			return _Atom('vec(delim: #none, '+', '.join(rows)+')')
		if name in ('limits','nolimits','displaylimits','right','end'):raise MathError('Unexpected '+value,token.position,'malformed-math')
		if name in ('{','}','%','&','_','#','$'):
			return _Atom('\\'+name if name in ('{','}') else _quote(name))
		if name=='\\':return _Atom('\\')
		raise AssertionError('Unregistered math command: '+name)

	def environment(self) -> _Atom:
		"""Translate a supported LaTeX math environment.

		Returns
		-------
		_Atom
			Value produced by the requested operation.
		"""
		name=literal(self.group()).strip();base=name.rstrip('*')
		matrix=base in MATRIX_DELIMITERS;cases=base in ('cases','dcases','rcases','drcases')
		if not matrix and not cases and base not in ALIGN_ENVIRONMENTS:raise self.error('Unsupported math environment '+name+'.')
		alignment, vertical_rules, expected_columns = self._environment_options(name, base, matrix)
		rows, metadata, horizontal_rules = self._environment_rows(name, matrix)
		if matrix:
			if not rows:raise self.error('Empty matrix requires at least one row.','malformed-math')
			if any(row.labels for row in metadata):raise self.error('Labels inside a matrix require review.')
			width=expected_columns or max(map(len,rows))
			if any(len(row)>width for row in rows):raise self.error('Too many array cells for the column definition.','malformed-math')
			rows=[row+['']*(width-len(row)) for row in rows]
			delim=MATRIX_DELIMITERS[base];value='#none' if delim is None else _quote(delim)
			options='delim: '+value+', align: #'+alignment
			if vertical_rules or horizontal_rules:
				vertical=[str(rule) for rule in vertical_rules if 0<rule<width]
				horizontal=[str(rule) for rule in horizontal_rules if 0<rule<len(rows)]
				if len(vertical)!=len(vertical_rules) or len(horizontal)!=len(horizontal_rules):self.notes.append(Diagnostic('info','math-layout',1,'Outer array rules are omitted.'))
				if vertical or horizontal:
					options+=', augment: #(vline: ('+','.join(vertical)+(',' if vertical else '')+'), hline: ('+','.join(horizontal)+(',' if horizontal else '')+'))'
			body='mat('+options+', '+'; '.join(', '.join(cell or '""' for cell in row) for row in rows)+')'
			return _Atom('script('+body+')' if base=='smallmatrix' else body)
		if cases:
			if any(len(row)>2 for row in rows):raise self.error('A cases row has more than two columns.','malformed-math')
			body='cases('+('reverse: #true, ' if 'rcases' in base else '')+', '.join(' & '.join(row) for row in rows)+')'
			return _Atom('display('+body+')' if base.startswith('d') else body)
		if self.depth==1 and not self.peek():
			self.top_environment=name;self.rows=metadata
			return _Atom(' \\\n'.join(row.body for row in metadata))
		if any(row.labels for row in metadata):raise self.error('Labels inside a nested alignment require review.')
		return _Atom('lr('+' \\\n'.join(row.body for row in metadata)+')')

	def _environment_options(self, name: str, base: str, matrix: bool) -> tuple[str, list[int], int]:
		"""Read supported alignment and column options before environment rows.

		Parameters
		----------
		name : str
			Full LaTeX environment name, including its optional star.
		base : str
			Environment name without its star.
		matrix : bool
			Whether the environment uses matrix column options.

		Returns
		-------
		tuple of str, list of int and int
			Alignment, vertical rule positions and expected column count.
		"""
		alignment='center';vertical_rules: list[int]=[];expected_columns=0
		if matrix and name.endswith('*') and self.peek()=='[':
			choice=literal(self.group('[',']')).strip()
			if choice not in ('l','c','r'):raise self.error('Unsupported matrix column alignment.')
			alignment={'l':'left','c':'center','r':'right'}[choice]
		if base in ('aligned','alignedat','gathered') and self.peek()=='[':
			choice=literal(self.group('[',']')).strip()
			if choice not in ('t','c','b'):raise self.error('Unsupported alignment position.')
			self.notes.append(Diagnostic('info','math-layout',1,'TeX inline alignment position uses the Typst default.'))
		if base=='array':
			columns=literal(self.group()).strip()
			if not re.fullmatch('[lcr| ]+',columns):raise self.error('Complex array column definitions require review.')
			for character in columns:
				if character=='|':vertical_rules.append(expected_columns)
				elif character in 'lcr':expected_columns+=1
			alignments={character for character in columns if character in 'lcr'}
			if len(alignments)==1:alignment={'l':'left','c':'center','r':'right'}[next(iter(alignments))]
			else:self.notes.append(Diagnostic('info','math-layout',1,'Mixed array column alignment uses native matrix centering.'))
		if base in ('alignat','alignedat'):
			count=literal(self.group()).strip()
			if not count.isdigit():raise self.error('Expected an alignat column count.','malformed-math')
		return alignment, vertical_rules, expected_columns

	def _close_environment(self, name: str) -> bool:
		"""Consume a matching closing marker when one is present.

		Parameters
		----------
		name : str
			Expected environment name.

		Returns
		-------
		bool
			Whether a closing marker was consumed and validated.
		"""
		if self.peek() != '\\end':return False
		self.take()
		if literal(self.group()).strip() != name:
			raise self.error('Mismatched math environment closing marker.', 'malformed-math')
		return True

	def _environment_rows(self, name: str, matrix: bool) -> tuple[list[list[str]], list[_Row], list[int]]:
		"""Read cells and rows while restoring surrounding label/macro scope.

		Parameters
		----------
		name : str
			Expected closing environment name.
		matrix : bool
			Whether matrix rules and an empty matrix body are recognized.

		Returns
		-------
		tuple of list, list and list of int
			Rows, per-row metadata and horizontal rule positions.
		"""
		outer_labels=self.labels;outer_macros=dict(self.macros)
		self.labels=[]
		rows: list[list[str]]=[];metadata: list[_Row]=[];horizontal_rules: list[int]=[]
		try:
			while True:
				if matrix and self.peek()=='\\hline':
					self.take();horizontal_rules.append(len(rows));continue
				if matrix and self._close_environment(name):break
				cells=[self.sequence(frozenset(('&','\\\\','\\end')))]
				while self.peek()=='&':self.take();cells.append(self.sequence(frozenset(('&','\\\\','\\end'))))
				rows.append(cells);metadata.append(_Row(' & '.join(cells),tuple(self.labels)))
				self.labels=[]
				if self._close_environment(name):break
				self.expect('\\\\')
				if self.peek()=='*':self.take()
				if self.peek()=='[':
					self.group('[',']')
					self.notes.append(Diagnostic('info','math-layout',1,'Explicit TeX row spacing omitted.'))
				if self._close_environment(name):break
		finally:
			self.labels=outer_labels
			self.macros=outer_macros;self.macros.update(self.global_macros)
		return rows, metadata, horizontal_rules


_ATOM_HANDLERS: dict[str, Callable[[_Parser, str, Token], _Atom]] = {}
# Registration follows the original command-family precedence.
for _names, _handler in (
	(('frac', 'dfrac', 'tfrac', 'cfrac', 'binom', 'dbinom', 'tbinom',
		'sqrt', 'root', 'genfrac'), _Parser._atom_fraction),
	((*FONTS, 'text', 'textrm', 'textnormal', 'mbox', 'textup', 'textbf',
		'textit', 'textsf', 'texttt', 'operatorname', 'mathop', 'mathrel',
		'mathbin', 'mathord', 'mathopen', 'mathclose', 'mathpunct', 'mathinner',
		*FUNCTIONS, *ACCENTS, 'overline', 'underline', 'overbrace', 'underbrace',
		'overbracket', 'underbracket', 'overparen', 'underparen'), _Parser._atom_styled),
	(('overset', 'underset', 'stackrel', 'prescript', 'abs', 'norm', 'bra',
		'ket', 'braket', 'xrightarrow', 'xleftarrow', 'not', 'cancel', 'bcancel',
		'xcancel', 'phantom', 'hphantom', 'vphantom', 'boxed', 'textcolor'), _Parser._atom_decorated),
	((*SPACING, 'hspace', 'kern', 'mkern', 'hskip', 'mskip'), _Parser._atom_spacing),
	(('left', 'middle', 'big', 'Big', 'bigg', 'Bigg', 'bigl', 'bigr', 'bigm',
		'Bigl', 'Bigr', 'Bigm', 'biggl', 'biggr', 'biggm', 'Biggl', 'Biggr', 'Biggm'), _Parser._atom_delimiter),
	(('label', 'ref', 'eqref', 'pageref'), _Parser._atom_reference),
	(('tag', 'notag', 'nonumber', 'displaybreak', 'allowdisplaybreaks',
		'raisetag', 'setcounter', 'addtocounter', 'setlength', 'addtolength',
		'numberwithin', 'shoveleft', 'shoveright', 'eqno', 'leqno', 'lyxlock',
		'lyxunlock', 'protect'), _Parser._atom_equation_setting),
	(('pmod', 'pod', 'substack', 'limits', 'nolimits', 'displaylimits',
		'right', 'end', '{', '}', '%', '&', '_', '#', '$', '\\'), _Parser._atom_special),
):
	for _name in _names:
		_ATOM_HANDLERS.setdefault(_name, _handler)


def translate_math(source: str, *, macros: Mapping[str,MathMacro] | None=None) -> MathTranslation:
	"""Translate a TeX formula using only local, declarative math definitions.

	Parameters
	----------
	source : str
		TeX math, optionally enclosed in dollar, bracket or environment markers.
	macros : mapping of str to MathMacro or None, optional
		Previously collected document definitions. They are copied, not mutated.

	Returns
	-------
	MathTranslation
		Complete native markup or an empty code field with source diagnostics.
		Unsupported input is never emitted as partly translated live math.
	"""
	initial=dict(macros or {});text=source.strip();display=False;wrapped=False;prefix=source[:len(source)-len(source.lstrip())]
	try:
		if len(source)>1_000_000:raise MathError('Math source limit exceeded.',0,'math-limit')
		for opening,closing,block in (('$$','$$',True),('\\[','\\]',True),('\\(','\\)',False),('$','$',False)):
			if text.startswith(opening):
				if not text.endswith(closing) or len(text)<len(opening)+len(closing):raise MathError('Missing closing math delimiter.',0,'malformed-math')
				text=text[len(opening):-len(closing)];display=block;wrapped=True;prefix+=opening;break
		if not wrapped and (opening_environment:=re.match(r'\\begin\{([^}]+)\}',text)):
			if opening_environment[1].rstrip('*') in ALIGN_ENVIRONMENTS:display=opening_environment[1]!='math'
		parser=_Parser(text,initial);body=parser.sequence()
		if parser.peek():raise parser.error('Unexpected trailing math input.','malformed-math')
		if len(body)>1_000_000:raise MathError('Math output limit exceeded.',0,'math-limit')
		diagnostics=list(parser.notes)
		labels=parser.labels
		if parser.top_environment:
			environment=parser.top_environment;base=environment.rstrip('*')
			display=base!='math' if base not in ('aligned','alignedat','split','gathered') or not wrapped else display
			if base in ('equation','displaymath','math') and len(parser.rows)!=1:raise MathError('Unexpected row break in a single equation.',0,'malformed-math')
			if len(parser.rows)>1 and any(row.labels for row in parser.rows):
				codes=[]
				for row in parser.rows:
					codes.append('$ '+(row.body or '""')+' $'+''.join(' <'+label+'>' for label in row.labels))
				diagnostics.append(Diagnostic('info','math-layout',1,'Labeled alignment rows are separate equations to retain their individual labels.'))
				return MathTranslation('\n\n'.join(codes),body,True,tuple(diagnostics),tuple(parser.macros.values()))
			labels=[label for row in parser.rows for label in row.labels]
			if len(labels)>1:raise MathError('Multiple labels on one equation require review.')
		code=('$ '+body+' $' if display else '$'+body+'$') if body else ''
		code+=''.join(' <'+label+'>' for label in labels)
		return MathTranslation(code,body,display,tuple(diagnostics),tuple(parser.macros.values()))
	except (MathError,RecursionError) as error:
		position=error.position if isinstance(error,MathError) else 0
		code=error.code if isinstance(error,MathError) else 'math-limit'
		message=str(error) if isinstance(error,MathError) else 'Math nesting or macro recursion limit exceeded.'
		line=prefix.count('\n')+text.count('\n',0,position)+1
		return MathTranslation('','',display,(Diagnostic('error',code,line,message),),tuple(initial.values()))
