"""Offline math symbols and explicit structural command mappings."""
from __future__ import annotations
from functools import lru_cache
from importlib.resources import files
import json
import re
import unicodedata


FUNCTIONS=frozenset('sin cos tan cot sec csc sinh cosh tanh coth sech csch arcsin arccos arctan arccot arcsec arccsc arsinh arcosh artanh exp ln log lg det dim gcd lcm hom ker arg deg Pr sup inf max min lim liminf limsup injlim projlim'.split())
FUNCTION_ALIASES={'lg':'op("lg")','Pr':'op("Pr")','injlim':'op("inj lim", limits: #true)','projlim':'op("proj lim", limits: #true)','liminf':'op("lim inf", limits: #true)','limsup':'op("lim sup", limits: #true)','hom':'op("Hom")','ker':'op("ker")','dim':'op("dim")','deg':'op("deg")','arg':'op("arg")','lcm':'op("lcm")'}
FUNCTION_ALIASES.update({name:'op('+json.dumps(name)+')' for name in ('arccot','arccsc','arcsec','arcosh','arsinh','artanh')})
ACCENTS={'hat':'̂','widehat':'̂','check':'̌','widecheck':'̌','tilde':'̃','widetilde':'̃','bar':'̄','vec':'⃗','overrightarrow':'⃗','overleftarrow':'⃖','overleftrightarrow':'⃡','dot':'̇','ddot':'̈','dddot':'⃛','ddddot':'⃜','breve':'̆','acute':'́','grave':'̀','mathring':'̊'}
FONTS={'mathrm':'upright','mathit':'italic','mathbf':'bold','boldsymbol':'bold','bm':'bold','mathsf':'sans','mathsfit':'sans','mathtt':'mono','mathbb':'bb','mathcal':'cal','mathscr':'scr','mathfrak':'frak','mathnormal':'italic'}
STYLES={'displaystyle':'display','textstyle':'inline','scriptstyle':'script','scriptscriptstyle':'sscript'}
SPACING={',':'0.16667em',':':'0.22222em',';':'0.27778em','!':'-0.16667em','quad':'1em','qquad':'2em','enspace':'0.5em','enskip':'0.5em','thinspace':'0.16667em','negthinspace':'-0.16667em','medspace':'0.22222em','thickspace':'0.27778em',' ':'0.33333em'}
DELIMITERS={'lbrace':'\\{','rbrace':'\\}','{':'\\{','}':'\\}','langle':'⟨','rangle':'⟩','lfloor':'⌊','rfloor':'⌋','lceil':'⌈','rceil':'⌉','lvert':'|','rvert':'|','vert':'|','lVert':'‖','rVert':'‖','Vert':'‖','|':'‖','backslash':'\\\\','lgroup':'⟮','rgroup':'⟯','lmoustache':'⎰','rmoustache':'⎱'}
MATRIX_DELIMITERS={'matrix':None,'smallmatrix':None,'pmatrix':'(','bmatrix':'[','Bmatrix':'{','vmatrix':'|','Vmatrix':'‖','array':None}
ALIGN_ENVIRONMENTS=frozenset(('align','alignat','flalign','eqnarray','aligned','alignedat','split','gather','gathered','multline','equation','displaymath','math'))


@lru_cache(maxsize=1)
def symbols() -> dict[str,str]:
	"""Return the LaTeX-to-Typst math symbol mapping.

	Returns
	-------
	dict[str, str]
		The LaTeX-to-Typst math symbol mapping.
	"""
	data: object=json.loads(files('tyx').joinpath('assets/latex_symbols.json').read_text(encoding='utf-8'))
	if not isinstance(data,dict):raise ValueError('Invalid bundled symbol table.')
	result={key[1:]:value for key,value in data.items() if isinstance(key,str) and isinstance(value,str) and re.fullmatch(r'\\[A-Za-z]+',key) and value and not unicodedata.category(value[0]).startswith('M')}
	result.update({'hbar':'ℏ','cdotp':'⋅','ldotp':'.','dots':'…','dotsc':'…','dotsb':'⋯','dotsm':'⋯','dotsi':'⋯','dotso':'…','backslash':'\\\\','smallint':'∫','iff':'⟺','implies':'⟹','impliedby':'⟸','ne':'≠','le':'≤','ge':'≥','to':'→','emptyset':'∅','varnothing':'∅','colon':'∶','lnot':'¬','land':'∧','lor':'∨','mod':'op("mod")','bmod':'op("mod")','degree':'°','lbrace':'\\{','rbrace':'\\}','lvert':'|','rvert':'|','lVert':'‖','rVert':'‖','vert':'|','Vert':'‖','lparen':'(','rparen':')','lbrack':'[','rbrack':']','Re':'ℜ','Im':'ℑ'})
	return result


def unicode_font(command: str, body: str) -> str | None:
	"""Map styled math characters to their Unicode alphabet equivalents.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	str | None
		Result of the operation, or None when no value is available.
	"""
	styles={'mathbb':'DOUBLE-STRUCK','mathbf':'BOLD','boldsymbol':'BOLD ITALIC','bm':'BOLD ITALIC','mathcal':'SCRIPT','mathfrak':'FRAKTUR','mathit':'ITALIC'}
	if command not in styles:return None
	plain=body.replace(' ','')
	if not plain or not all(character.isascii() and character.isalnum() for character in plain):return None
	holes={'mathbb':{'C':'ℂ','H':'ℍ','N':'ℕ','P':'ℙ','Q':'ℚ','R':'ℝ','Z':'ℤ'},'mathcal':dict(zip('BEFHILMR ego','ℬℰℱℋℐℒℳℛ ℯℊℴ')),'mathfrak':dict(zip('CHIRZ','ℭℌℑℜℨ')),'mathit':{'h':'ℎ'}}
	result=[]
	for character in plain:
		if character in holes.get(command,{}):result.append(holes[command][character]);continue
		name='DIGIT '+unicodedata.name(character).removeprefix('DIGIT ') if character.isdigit() else ('CAPITAL ' if character.isupper() else 'SMALL ')+character.upper()
		try:result.append(unicodedata.lookup('MATHEMATICAL '+styles[command]+' '+name))
		except KeyError:return None
	return ' '.join(result)
