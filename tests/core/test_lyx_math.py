"""Compile translated TeX structures and verify binding and failure contracts."""
from __future__ import annotations
from pathlib import Path
import pytest
from tyx.core.lyx.math_translation import collect_macros, translate_math
from tyx.core.lyx.math_translation.symbols import ACCENTS, FUNCTIONS, FONTS, symbols
from tyx.services.compilation import compile_source
from tests.core.test_lyx_import import convert, inset, paragraph
from tests.core.test_lyx import native
from tyx.core.lyx import import_lyx, parse_lyx
from tyx.core.syntax import Index
from tyx.core.lexing import argument_spans, group_end


FORMULAS=[
	r'\alpha+\beta+\Gamma+\varepsilon+\varphi',
	r'\sum_{i=1}^{n} x_i\cdot y^2 + \prod_{k=0}^m z_k',
	r'\int_0^\infty e^{-x^2}\,\mathrm{d}x+\iint_D f\,dx\,dy',
	r'\nabla\cdot\mathbf{F}=\frac{\partial u}{\partial t}',
	r'\frac{a+b}{c_d}+\sqrt[3]{x}',
	r'\dfrac{1}{1+\tfrac{1}{x}}+\dbinom{n}{k}',
	r'{a+b}^2+\frac12+x_12+x^{ab}_{ij}',
	r'\left\{x\in\mathbb{R}:x>0\right\}',
	r'\left.\frac{du}{dx}\right|_{x=0}',
	r'\left\langle x\middle|y\right\rangle',
	r'\bigl(\frac{1}{x}\bigr)+\Bigg\Vert x\Bigg\Vert',
	r'\begin{pmatrix}a&b\\c&d\end{pmatrix}',
	r'\begin{bmatrix}1&0\\0&1\end{bmatrix}',
	r'\begin{Bmatrix}a\\b\end{Bmatrix}',
	r'\begin{vmatrix}a&b\\c&d\end{vmatrix}',
	r'\begin{Vmatrix}a&b\\c&d\end{Vmatrix}',
	r'\begin{smallmatrix}1&2\\3&4\end{smallmatrix}',
	r'\begin{array}{cc}a&b\\c&d\end{array}',
	r'\begin{pmatrix}\frac{1}{x}&\sqrt{2}\\\alpha&\begin{matrix}a&b\end{matrix}\end{pmatrix}',
	r'f(x)=\begin{cases}x^2&\text{if }x>0\\-x&\text{otherwise}\end{cases}',
	r'\begin{aligned}a&=b+c\\d&=e\end{aligned}',
	r'\underbrace{a+b+c}_{n\text{ terms}}+\overbrace{x+y}^{2}',
	r'\overset{\mathrm{def}}{=}+\underset{x\to0}{\lim}+\stackrel{!}{=}',
	r'\xrightarrow[a]{b}+\xleftarrow{n}',
	r'\not\in+\not=+\not\leq+\not\subseteq',
	r'\operatorname{rank}(A)+\operatorname*{argmax}_{x\in X} f(x)',
	r'\lim_{x\to0}\frac{\sin x}{x}+\log_2 n+\lg n',
	r'\sum\limits_{i=1}^n x_i+\int\nolimits_a^b f(x)dx',
	r'\sum_{\substack{1\le i\le n\\i\ne j}} x_i',
	r'{a\over b}+{c\atop d}+{n\choose k}+{x\brace y}',
	r'\genfrac{[}{]}{0pt}{0}{n}{k}+\genfrac{}{}{}{}{a}{b}',
	r'\prescript{14}{6}{C}+\bra{x}\ket{y}+\norm{v}',
	r'\hspace{2em}a\,b\!c\;d\quad e\mkern2mu f',
	r'\text{50\% of A\&B} + \texttt{a\_b} + \text{\#hash \$dollar}',
	r'\boxed{x^2}+\phantom{z}+\hphantom{x}+\vphantom{y}',
	r'\cancel{x}+\bcancel{y}+\xcancel{z}',
	r'\textcolor{red}{x}+\textcolor{\#aa0000}{y}',
	r'\mathop{\sum}_{i=1}^n x_i+\mathrel{\rightarrow}+\mathbin{\circ}',
	r'{\bf A}+{\rm sin}+{\cal L}+{\displaystyle\sum_{i=1}^n x_i}',
	r"f''(x)+g^{\prime}(t)",
	r'\frac{}{}+\sqrt{}+{}^tA',
	r'\begin{array}{c|c}1&2\\\hline3&4\\\hline\end{array}',
	r'\begin{pmatrix*}[r]1&2\\3&4\end{pmatrix*}',
	r'\begin{aligned}[t]x&=1\\y&=2\end{aligned}',
	r'\text{if $x>0$ and \textbf{yes}}',
	r'\text{if \ensuremath{x\in\mathbb{R}}}',
	r'\abs*{x}+\norm*{v}+\cfrac[l]{1}{x}',
	r'\surd+\root3\of{x}+\ldotp+\lparen x\rparen',
]


@pytest.mark.parametrize('source',FORMULAS)
def test_structures_compile_to_native_typst(source: str, tmp_path: Path) -> None:
	"""Verify structures compile to native Typst.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=translate_math('$'+source+'$')
	assert result.complete,result.diagnostics
	assert result.code and compile_source(result.code,tmp_path).startswith(b'%PDF')
	index=Index(result.code)
	assert len(index.equations)==1 and result.code[index.equations[0].start:index.equations[0].end]==result.code


@pytest.mark.parametrize('command',sorted(ACCENTS))
def test_accent_commands_compile(command: str, tmp_path: Path) -> None:
	"""Verify accent commands compile.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=translate_math('$\\'+command+'{x+y}$')
	assert result.complete,result.diagnostics
	assert compile_source(result.code,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('command',sorted(FUNCTIONS))
def test_operator_commands_compile(command: str, tmp_path: Path) -> None:
	"""Verify operator commands compile.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=translate_math('$\\'+command+' x$')
	assert result.complete,result.diagnostics
	assert compile_source(result.code,tmp_path).startswith(b'%PDF')


@pytest.mark.parametrize('command',sorted(FONTS))
def test_font_commands_compile(command: str, tmp_path: Path) -> None:
	"""Verify font commands compile.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=translate_math('$\\'+command+'{AB}+\\'+command+'{\\alpha}$')
	assert result.complete,result.diagnostics
	assert compile_source(result.code,tmp_path).startswith(b'%PDF')


def test_symbols_are_unicode_and_scripts_bind_to_correct_groups() -> None:
	"""Verify symbols are unicode and scripts bind to correct groups."""
	assert translate_math(r'$\alpha\times\beta\cdot\gamma+\int_a^b x\,dx+\sum_i x_i$').body=='α × β ⋅ γ + ∫_a^b x #h(0.16667em) d x + ∑_i x_i'
	assert translate_math(r'$x_12+y^{ab}+{a+b}^2$').body=='x_1 2 + y^(a b) + attach(a + b, t: 2)'
	assert translate_math(r'$\mathbb{R}+\mathcal{E}+\hbar$').body=='ℝ + ℰ + ℏ'
	assert translate_math(r'$abc$').body=='a b c'
	assert translate_math(r'$\mathbf{x}+\boldsymbol{x}$').body=='𝐱 + 𝒙'


@pytest.mark.parametrize('opening,closing,display',[('$','$',False),('$$','$$',True),(r'\(',r'\)',False),(r'\[',r'\]',True)])
def test_inline_and_display_delimiters(opening: str, closing: str, display: bool) -> None:
	"""Verify inline and display delimiters.

	Parameters
	----------
	opening : str
		Opening delimiter or beginning of the source construct.
	closing : str
		Closing delimiter or end of the source construct.
	display : bool
		Whether to enable display for this operation.
	"""
	result=translate_math(opening+'x^2'+closing)
	assert result.complete and result.display is display
	assert result.code==('$ x^2 $' if display else '$x^2$')


def test_equation_settings_are_discarded_but_labels_and_rows_survive(tmp_path: Path) -> None:
	"""Verify equation settings are discarded but labels and rows survive.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	result=translate_math(r'\begin{align}x&=1\label{eq:x}\\y&=2\notag\\z&=3\tag{A}\label{eq:z}\end{align}')
	assert result.complete,result.diagnostics
	assert '#math.equation' not in result.code and 'numbering:' not in result.code
	assert '(A)' not in result.code
	assert '<eq:x>' in result.code and '<eq:z>' in result.code
	index=Index(result.code)
	assert len(index.all_equations)==3 and len(index.components)==3
	assert {target.label.name for target in index.targets if target.label}=={'eq:x','eq:z'}
	assert compile_source('#set math.equation(numbering: "(1)")\n'+result.code+'\nSee @eq:x and @eq:z.',tmp_path).startswith(b'%PDF')
	assert '#math.equation' not in translate_math(r'\begin{align*}x&=1\\y&=2\end{align*}').code


def test_macros_expand_by_tokens_with_optional_and_nested_arguments(tmp_path: Path) -> None:
	"""Verify macros expand by tokens with optional and nested arguments.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	preamble=r'\newcommand{\R}{\mathbb{R}}\newcommand{\quot}[2][x]{\frac{#1}{#2}}\def\sq#1{#1^{2}}\DeclareMathOperator*{\argmin}{arg min}'
	macros,errors=collect_macros(preamble)
	assert not errors
	result=translate_math(r'$\quot[\sq{a}]{b}+\quot{c}+\R+\argmin_{x\in\R} f(x)$',macros={item.name:item for item in macros})
	assert result.complete,result.diagnostics
	assert 'frac(a^2, b)' in result.code and 'frac(x, c)' in result.code and 'ℝ' in result.code
	assert compile_source(result.code,tmp_path).startswith(b'%PDF')
	assert translate_math(r'$\newcommand{\foo}{a+b}\frac\foo{2}$').body=='frac(a + b, 2)'


@pytest.mark.parametrize('source',[
	r'$\unknown{a}$',r'$\input{secret}$',r'$\frac{a}$',r'$x_{a$',r'$x^2^3$',
	r'$x_1_2$',r'$\begin{pmatrix}a&b\end{bmatrix}$',r'$\left(x$',
	r'$x$',r'$\begin{tikzpicture}x\end{tikzpicture}$',
])
def test_unsupported_or_malformed_math_never_emits_partial_code(source: str) -> None:
	"""Verify unsupported or malformed math never emits partial code.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.
	"""
	if source=='$x$':source='$x'  # Missing wrapper closer.
	result=translate_math(source)
	assert not result.complete and result.code=='' and result.body==''
	assert result.diagnostics and result.diagnostics[0].severity=='error'


def test_limits_and_percent_comments_do_not_hang_or_execute() -> None:
	"""Verify limits and percent comments do not hang or execute."""
	assert translate_math('$a % ignored\n+b$').body=='a + b'
	for source in (r'$\newcommand{\a}{\a}\a$',r'$\newcommand{\a}{\a\a}\a$','$'+'{'*150+'x'+'}'*150+'$'):
		result=translate_math(source)
		assert not result.complete and result.code==''
	assert not translate_math(r'$\text{\input{secret}}$').complete


def test_symbol_corpus_compiles_in_native_math(tmp_path: Path) -> None:
	"""Verify symbol corpus compiles in native math.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	formulas=[result.code for name in symbols() if (result:=translate_math('\\'+name)).complete and result.code]
	assert len(formulas)>2300
	for start in range(0,len(formulas),100):
		assert compile_source('\n\n'.join(formulas[start:start+100]),tmp_path).startswith(b'%PDF')


def test_definition_scopes_and_conditional_preambles_are_explicit() -> None:
	"""Verify definition scopes and conditional preambles are explicit."""
	assert not translate_math(r'${\newcommand{\foo}{x}}\foo$').complete
	assert translate_math(r'${\gdef\foo{x}}\foo$').complete
	macros,errors=collect_macros(r'\iffalse\newcommand{\foo}{x}\fi\newcommand{\bar}{y}')
	assert {macro.name for macro in macros}=={'bar'} and errors
	assert not translate_math(r'${a\over b\over c}$').complete
	assert translate_math(r'$\newcommand{\foo}[1][{]}]{#1}\foo$').complete
	assert translate_math(r'$\providecommand{\frac}[2]{bad}\frac12$').body=='frac(1, 2)'


def test_native_math_diagnostics_point_to_the_command_line() -> None:
	"""Verify native math diagnostics point to the command line."""
	formula=inset('Formula \\[','x +\n\\unknowncommand{x}\n\\]')
	source=native(paragraph('Standard',formula))
	result=import_lyx(parse_lyx(source))
	line=next(i for i,value in enumerate(source.decode().splitlines(),1) if value==r'\unknowncommand{x}')
	assert any(item.code=='unsupported-math' and item.line==line for item in result.diagnostics)


def test_math_inside_raw_latex_translates_without_running_other_latex(tmp_path: Path) -> None:
	"""Verify math inside raw latex translates without running other latex.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	ert=inset('ERT','status collapsed\n'+paragraph('Plain Layout',r'\backslash'+'\n'+r'[\backslash'+'\n'+r'frac{1}{x}\backslash'+'\n]'))
	result=convert(paragraph('Standard',ert))
	assert '$ frac(1, x) $' in result.text
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')


def test_note_math_macros_do_not_escape_their_environment() -> None:
	"""Verify note math macros do not escape their environment."""
	definition=inset('FormulaMacro',r'\newcommand{\hidden}{x}')
	note=inset('Note Note','status collapsed\n'+paragraph('Plain Layout',definition))
	result=convert(paragraph('Standard',note+inset(r'Formula $\hidden$','')))
	assert any(item.code=='unsupported-math' for item in result.diagnostics)
	assert r'\hidden' in result.text


def test_injected_math_content_stays_in_one_argument_and_content_group() -> None:
	"""Verify injected math content stays in one argument and content group."""
	code=translate_math(r'$\boxed{\frac{a}{b}}+\text{if $x>0$}$').code
	source='f('+code+', [following])'
	parts=argument_spans(source,2,len(source)-1)
	assert len(parts)==2 and source[parts[0].start:parts[0].end]==code
	assert group_end('['+code+']',0)==len(code)+2


def test_body_math_macros_expand_while_preamble_definitions_are_ignored(tmp_path: Path) -> None:
	"""Verify body math macros expand while preamble definitions are ignored.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	header='\\begin_preamble\n\\newcommand{\\R}{\\mathbb{R}}\n\\end_preamble\n'
	definition=inset('FormulaMacro',r'\newcommand{\sq}[1]{#1^2}')
	formula=inset(r'Formula $\sq{x}$','')+inset(r'Formula $\R$','')
	unknown=inset(r'Formula $\unknown{x}$','')
	source=native(paragraph('Standard',definition+formula+unknown),header)
	document=parse_lyx(source);result=import_lyx(document)
	assert '$x^2$' in result.text and 'LyX untranslated math' in result.text
	assert 'ℝ' not in result.text and r'\newcommand{\R}' not in result.text
	assert r'\unknown{x}' in result.text
	assert any(item.code=='unsupported-math' and item.line>1 for item in result.diagnostics)
	assert document.original_bytes==source
	assert compile_source(result.text,tmp_path).startswith(b'%PDF')
