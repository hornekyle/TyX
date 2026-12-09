"""Preserve the literal bodies declared by the custom PythonTeX LyX module."""
from __future__ import annotations
from dataclasses import dataclass
import json
import re
from tyx.core.lyx.model import LyXDocument, Node


BLOCK_INSETS=frozenset(('PyCode','PyBlock','PyVerbatim','PySub','PyConsole'))
INLINE_INSETS=frozenset(('Py','PyC','PyB','PyV','PyS'))
PYTHON_INSETS=BLOCK_INSETS|INLINE_INSETS

PYTHON_NAMES={name.casefold():name for name in PYTHON_INSETS}


@dataclass(frozen=True)
class PythonTeXCall:
	"""One standalone raw PythonTeX command or environment.

	Parameters
	----------
	name : str
		Canonical module inset name.
	code : str
		Literal code body without TeX delimiters.
	session : str or None
		Explicit optional session, if supplied.
	"""
	name: str
	code: str
	session: str | None=None


def python_name(name: str) -> str | None:
	"""Resolve a PythonTeX inset or LaTeX name without case sensitivity.

	Parameters
	----------
	name : str
		Inset or command name.

	Returns
	-------
	str or None
		Canonical module spelling, or no recognized PythonTeX name.
	"""
	return PYTHON_NAMES.get(name.casefold())


def _group(source: str, position: int, opening: str, closing: str) -> tuple[str,int] | None:
	"""Read a balanced argument group from PythonTeX source.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.
	position : int
		Position at which the operation applies.
	opening : str
		Opening delimiter or beginning of the source construct.
	closing : str
		Closing delimiter or end of the source construct.

	Returns
	-------
	tuple[str, int] | None
		Collected values in the order and structure defined by this
		operation.
	"""
	if position>=len(source) or source[position]!=opening:return None
	start=position+1;depth=1;position=start
	while position<len(source):
		character=source[position]
		if character=='\\':position+=2;continue
		if character==opening:depth+=1
		elif character==closing:
			depth-=1
			if depth==0:return source[start:position],position+1
		position+=1
	return None


def parse_pythontex(source: str) -> PythonTeXCall | None:
	"""Recognize complete raw PythonTeX calls without interpreting their code.

	Parameters
	----------
	source : str
		Decoded standalone ERT payload.

	Returns
	-------
	PythonTeXCall or None
		Canonical command/environment, literal code and optional session. Mixed,
		unclosed or unfamiliar LaTeX remains available to the normal fallback.
	"""
	source=source.strip()
	match=re.match(r'\\([A-Za-z]+)\*?\s*',source)
	if match is None:return None
	position=match.end();environment=match[1].casefold()=='begin'
	if environment:
		group=_group(source,position,'{','}')
		if group is None:return None
		spelling,position=group;name=python_name(spelling)
		if name not in BLOCK_INSETS:return None
	else:name=python_name(match[1])
	if name is None:return None
	option_position=position
	while option_position<len(source) and source[option_position] in ' \t':option_position+=1
	session=None
	if option_position<len(source) and source[option_position]=='[':
		group=_group(source,option_position,'[',']')
		if group is None:return None
		session,position=group
	if not environment:
		while position<len(source) and source[position].isspace():position+=1
	if environment:
		closing=re.search(r'\\end\s*\{'+re.escape(spelling)+r'\}\s*$',source[position:],flags=re.IGNORECASE)
		if closing is None:return None
		code=source[position:position+closing.start()]
		# Remove structural boundary newlines, retaining code indentation.
		code=re.sub(r'^[ \t]*\r?\n','',code,count=1)
		code=code.removesuffix('\r\n').removesuffix('\n')
		return PythonTeXCall(name,code,session)
	group=_group(source,position,'{','}')
	if group is None:return None
	code,position=group
	if source[position:].strip():return None
	return PythonTeXCall(name,code,session)



def literal_nodes(node: Node) -> tuple[Node,...]:
	"""Find literal descendants while retaining nested content-bearing insets.

	Parameters
	----------
	node : Node
		PythonTeX inset.

	Returns
	-------
	tuple of Node
		Nodes whose text belongs to pass-through code or session arguments.
	"""
	result: list[Node]=[];pending=list(reversed(node.children))
	while pending:
		item=pending.pop()
		if item.kind=='inset' and item.name not in ('Argument','ERT','Newline','space'):continue
		result.append(item);pending.extend(reversed(item.children))
	return tuple(result)


def literal_parts(node: Node) -> tuple[str | Node,...]:
	"""Decode literal code interspersed with nested inset placeholders.

	Parameters
	----------
	node : Node
		PythonTeX inset or session argument.

	Returns
	-------
	tuple of str or Node
		Code chunks and embedded insets in their original order. Paragraphs
		become newlines; physical source wrapping does not add newlines.
	"""
	parts: list[str | Node]=[];buffer: list[str]=[]
	pending: list[Node | str]=[node]
	while pending:
		item=pending.pop()
		if isinstance(item,str):buffer.append(item);continue
		if item.kind=='text':buffer.append(item.value.removesuffix('\n').removesuffix('\r').replace('\\backslash','\\'))
		elif item.kind=='directive':
			if item.name=='backslash':buffer.append('\\')
		elif item.kind=='inset' and item.name=='Argument' and item is not node:continue
		elif item.kind=='inset' and item.name=='Newline':buffer.append('\n')
		elif item.kind=='inset' and item.name=='space':buffer.append('\t' if 'tab' in item.value.lower() else ' ')
		elif item.kind=='inset' and item is not node and item.name!='ERT':
			if buffer:parts.append(''.join(buffer));buffer.clear()
			parts.append(item)
		else:
			children: list[Node | str]=[];previous_layout=False
			for child in item.children:
				if child.kind=='payload':continue
				if child.kind=='layout':
					if previous_layout:children.append('\n')
					previous_layout=True
				children.append(child)
			pending.extend(reversed(children))
	if buffer:parts.append(''.join(buffer))
	return tuple(parts)


def literal_body(document: LyXDocument, node: Node) -> str:
	"""Decode a literal session argument, preserving unfamiliar source.

	Parameters
	----------
	document : LyXDocument
		Parsed source used for embedded constructs.
	node : Node
		Native argument inset.

	Returns
	-------
	str
		Literal text with native paragraph boundaries preserved.
	"""
	return ''.join(part if isinstance(part,str) else document.raw(part) for part in literal_parts(node))


def raw_python(source: str, *, block: bool) -> str:
	"""Encode Python as native raw content with collision-free backtick fences.

	Parameters
	----------
	source : str
		Literal Python code or substitution template.
	block : bool
		Whether the module declares a block environment.

	Returns
	-------
	str
		Native Typst raw markup preserving code without executing it.
	"""
	if not block and '`' not in source:return '`'+source+'`'
	longest=max((len(match[0]) for match in re.finditer(r'`+',source)),default=0)
	fence='`'*max(3,longest+1)
	if block:return fence+'python\n'+source+'\n'+fence
	if '\n' not in source and '\r' not in source and not source.endswith('`'):
		return fence+'python '+source+fence
	return '#raw('+json.dumps(source,ensure_ascii=False)+', lang: "python", block: false)'
