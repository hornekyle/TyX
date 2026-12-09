"""Convert basic LyX structure to editable Typst without executing TeX."""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from tyx.core.lyx.model import Diagnostic, LyXDocument, Node
from tyx.core.lyx.pythontex import BLOCK_INSETS, literal_body, literal_nodes, literal_parts, parse_pythontex, python_name, raw_python
from tyx.core.lexing import REF, group_end, opaque_end, valid_label_name
from tyx.core.lyx.math_translation import MathMacro, translate_math


SPECIAL_CHARACTERS={'LyX':'LyX','TeX':'TeX','LaTeX':'LaTeX','ldots':'…','endofsentence':'.','menuseparator':' → ','nobreakdash':'‑','softhyphen':'\u00ad','\\-':'\u00ad','\\ldots{}':'…','\\slash{}':'/'}
FRONT_MATTER=frozenset(('title','subtitle','author','date','institute','dedication','publishers','extratitle','titlehead','subject','abstract','keywords','address','email','affiliation','thanks','titleback','uppertitleback','lowertitleback'))
REFERENCE_COMMANDS=frozenset(('ref','eqref','formatted','pageref','vref','vpageref','prettyref','labelonlyref'))
INLINE_NATIVE=re.compile(r'\\(?:SpecialChar(?:NoPassThru)?[ \t]+(\S+)|backslash\b)')
INSET_DISPLAY_SETTINGS={
	'Graphics':frozenset(('lyxscale','display','groupId')),
	'External':frozenset(('lyxscale','display')),
	'Box':frozenset(('position','hor_pos','has_inner_box','inner_pos','use_parbox','use_makebox','width','special','height','height_special','thickness','separation','shadowsize')),
	'listings':frozenset(('inline',)),
	'Listings':frozenset(('inline',)),
}
INSET_DEFAULT_SETTINGS={
	'Graphics':{'rotateAngle':frozenset(('0','0.0')),'scale':frozenset(('100','100.0')),
		'clip':frozenset(('false','0')),'draft':frozenset(('false','0')),
		'noUnzip':frozenset(('false','0')),'scaleBeforeRotation':frozenset(('false','0'))},
	'CommandInset':{'literal':frozenset(('false','0')),'caps':frozenset(('false','0'))},
	'Float':{'wide':frozenset(('false','0')),'sideways':frozenset(('false','0'))},
}
TABLE_PRESENTATION_SETTINGS=frozenset(('alignment','valignment','tabularvalignment','width','pwidth','special','usebox','topline','bottomline','leftline','rightline','toplinespace','bottomlinespace','interlinespace','rotate','decimal_point'))
TABLE_ATTRIBUTE=re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')


@dataclass(frozen=True)
class LyXImport:
	"""Converted Typst source and findings for the initial import stage.

	Parameters
	----------
	text : str
		Editable Typst source; deferred material is retained in comments.
	diagnostics : tuple of Diagnostic
		Parser findings followed by conversion limitations with source lines.
	"""
	text: str
	diagnostics: tuple[Diagnostic,...]


def _escape(text: str) -> str:
	"""Escape LyX prose characters that would introduce Typst markup.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	return re.sub(r'([\\#*$\[\]<>_`@=+\-/])',r'\\\1',text)


def _comment(label: str, source: str) -> str:
	# Ordinary block comments preserve inline paragraph flow. Arbitrary source
	# containing comment delimiters uses line comments to retain it safely.
	"""Preserve unsupported LyX content as Typst comments.

	Parameters
	----------
	label : str
		Label identifying the item or reference target.
	source : str
		LyX or LaTeX source being parsed or translated.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	if '/*' in source or '*/' in source:
		return '\n// LyX '+label+'\n'+''.join('// '+line+'\n' for line in source.splitlines())
	return '/* LyX '+label+'\n'+source+'\n*/'


def _name(value: str) -> str:
	"""Normalize a LyX environment name for a Typst command.

	Parameters
	----------
	value : str
		Value to validate, assign or convert.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	name=re.sub(r'[^\w-]+','-',value.strip(),flags=re.UNICODE).strip('-') or 'environment'
	return name if not name[0].isdigit() else 'environment-'+name


def _properties(node: Node) -> dict[str,str]:
	"""Collect the key-value settings declared by a LyX inset.

	Parameters
	----------
	node : Node
		Parsed syntax node to inspect or translate.

	Returns
	-------
	dict[str, str]
		Mapping containing the requested or normalized values.
	"""
	properties: dict[str,str]={}
	for child in node.children:
		if child.kind!='payload':continue
		parts=child.value.strip().split(None,1)
		if len(parts)!=2:continue
		value=parts[1]
		if value.startswith('"') and value.endswith('"'):
			try:decoded: object=json.loads(value)
			except ValueError:decoded=value[1:-1]
			if isinstance(decoded,str):value=decoded
		properties[parts[0]]=value
	return properties


def _latex_source(node: Node) -> str:
	"""Recover the literal LaTeX source stored in a LyX inset.

	Parameters
	----------
	node : Node
		Parsed syntax node to inspect or translate.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	paragraphs=[]
	for layout in node.children:
		if layout.kind=='layout':
			paragraphs.append(''.join(child.value.replace('\\backslash','\\') if child.kind=='text' else '\\' if child.kind=='directive' and child.name=='backslash' else '' for child in layout.children))
	return '\n'.join(paragraphs).strip()


def _latex_front_matter(source: str) -> bool:
	"""Recognize LaTeX metadata that should not become document content.

	Parameters
	----------
	source : str
		LyX or LaTeX source being parsed or translated.

	Returns
	-------
	bool
		Whether the requested operation or condition succeeded.
	"""
	position=0;found=False
	while position<len(source):
		match=re.match(r'\\([A-Za-z]+)\*?\s*',source[position:])
		if match is None:return False
		command=match[1].lower();position+=match.end()
		if command in ('maketitle','frontmatter','mainmatter','backmatter'):
			found=True;continue
		if command not in FRONT_MATTER:return False
		if position<len(source) and source[position]=='[':
			end=source.find(']',position+1)
			if end<0:return False
			position=end+1
			while position<len(source) and source[position].isspace():position+=1
		if position>=len(source) or source[position]!='{':return False
		depth=1;position+=1
		while position<len(source) and depth:
			character=source[position];position+=1
			if character=='\\':position+=1
			elif character=='{':depth+=1
			elif character=='}':depth-=1
		if depth:return False
		while position<len(source) and source[position].isspace():position+=1
		found=True
	return found


def _semantic_command(node: Node) -> tuple[str,str] | None:
	"""Recognize content-bearing commands in an inset declaration.

	Parameters
	----------
	node : Node
		Parsed syntax node to inspect or translate.

	Returns
	-------
	tuple[str, str] | None
		Collected values in the order and structure defined by this
		operation.
	"""
	if node.kind!='inset':return None
	if node.name=='CommandInset':
		properties=_properties(node);command=properties.get('LatexCommand',node.value)
		if command=='label':return command,properties.get('name','')
		if command in REFERENCE_COMMANDS:return command,properties.get('reference','')
	if node.name=='ERT':
		match=re.fullmatch(r'\\([A-Za-z]+)\*?\s*\{([^{}]*)\}',_latex_source(node))
		if match and match[1] in REFERENCE_COMMANDS|{'label'}:return match[1],match[2].strip()
	return None


def _discard_inset_setting(kind: str, key: str, value: str) -> bool:
	"""Identify inset settings that affect presentation rather than content.

	Parameters
	----------
	kind : str
		Category identifying the source construct or requested operation.
	key : str
		Key identifying the requested item or cached result.
	value : str
		Value to validate, assign or convert.

	Returns
	-------
	bool
		Whether the requested operation or condition succeeded.
	"""
	if key=='status' or key in INSET_DISPLAY_SETTINGS.get(kind,frozenset()):return True
	defaults=INSET_DEFAULT_SETTINGS.get(kind,{})
	return value.strip('"') in defaults.get(key,frozenset())


def _comment_source(document: LyXDocument, node: Node) -> str:
	# Only inspect metadata children of insets. Identical words in paragraph
	# text, raw TeX and opaque math remain content, never settings.
	"""Preserve source lines as valid Typst line comments.

	Parameters
	----------
	document : LyXDocument
		Source document or shared document model.
	node : Node
		Parsed syntax node to inspect or translate.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	removed: list[tuple[int,int]]=[]
	pending=[node]
	while pending:
		current=pending.pop()
		if current.kind=='inset' and current.name in ('Formula','FormulaMacro'):continue
		for child in current.children:
			if current.kind=='inset' and child.kind=='payload':
				property_parts=child.value.strip().split(None,1)
				if len(property_parts)==2 and _discard_inset_setting(current.name,property_parts[0],property_parts[1]):
					removed.append((child.start,child.end));continue
			pending.append(child)
	parts: list[str]=[];position=node.start
	for start,end in sorted(removed):
		parts.append(document.text[position:start]);position=end
	parts.append(document.text[position:node.end])
	return ''.join(parts)


def _table_notes(node: Node) -> str:
	"""Collect table settings that need an explanatory import comment.

	Parameters
	----------
	node : Node
		Parsed syntax node to inspect or translate.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	notes: list[str]=[]
	pending=[node]
	while pending:
		item=pending.pop()
		pending.extend(child for child in reversed(item.children) if child.kind=='table')
		if item.kind=='payload':
			notes.append(f'LyX line {item.line}: '+item.value.strip());continue
		attributes=[]
		for match in TABLE_ATTRIBUTE.finditer(item.value):
			key,value=match[1],match[2]
			if key in TABLE_PRESENTATION_SETTINGS:continue
			if item.name=='lyxtabular' and key in ('version','rows','columns'):continue
			if key in ('multicolumn','multirow'):continue
			if item.name=='row' and key in ('endhead','endfirsthead','endfoot','endlastfoot','caption','newpage'):continue
			attributes.append(match[0])
		# Preserve unfamiliar markup rather than silently dropping its syntax.
		unparsed=TABLE_ATTRIBUTE.sub('',item.value).strip()
		if unparsed:attributes.append(unparsed)
		if attributes:notes.append(f'{item.name}, LyX line {item.line}: '+', '.join(attributes))
		pending.extend(child for child in reversed(item.children) if child.kind=='payload' and child.value.lstrip().startswith('<'))
	return '\n'.join(notes)


def _content_block(content: str) -> str:
	"""Wrap converted inset content in a Typst content block.

	Parameters
	----------
	content : str
		Content to insert, serialize or display.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	return '[\n'+content+'\n]' if '\n' in content else '['+content+']'


def _definition_parts(body: str) -> tuple[str,str]:
	"""Split a definition item into its term and explanatory body.

	Parameters
	----------
	body : str
		Body content or syntax node being processed.

	Returns
	-------
	tuple[str, str]
		Collected values in the order and structure defined by this
		operation.
	"""
	position=0;markers: list[str]=[]
	while position<len(body):
		character=body[position]
		if character=='\\' or body.startswith(('/*','//'),position):
			position=opaque_end(body,position);continue
		if character in '[(':
			end=group_end(body,position)
			if end is not None:position=end;continue
		if character in '*_':
			if markers and markers[-1]==character:markers.pop()
			else:markers.append(character)
		if character==' ':
			return body[:position]+''.join(reversed(markers)),''.join(markers)+body[position+1:]
		position+=1
	return body,''


_INSET_ENVIRONMENTS = {'Note': 'note', 'Foot': 'footnote', 'Marginal': 'footnote'}
_BODY_INSETS = frozenset(('Text', 'Argument', 'Caption', 'Tabular'))
_LITERAL_INSETS = {'Newline': '\\\n', 'Newpage': '#pagebreak()'}


class _Converter:
	def __init__(self, document: LyXDocument) -> None:
		"""Initialize the converter.

		Parameters
		----------
		document : LyXDocument
			Source document or shared document model.
		"""
		self.document=document
		self.body=next(node for node in document.root.walk() if node.kind=='block' and node.name=='body')
		self.nodes: list[Node]=[]
		self.literal_descendants: set[int]=set()
		pending=[self.body]
		while pending:
			node=pending.pop();self.nodes.append(node)
			if node.kind=='layout' and node.name.lower().rstrip('*') in FRONT_MATTER:continue
			if node.kind=='inset' and node.name=='Flex' and python_name(node.value) is not None:
				self.literal_descendants.update(id(item) for item in literal_nodes(node))
			pending.extend(reversed(node.children))
		self.findings=list(document.diagnostics)
		self.rendered: dict[int,str]={}
		self.math_results: dict[int,str]={}
		self.float_captions: dict[int,list[Node]]={}
		self.float_labels: dict[int,list[str]]={}
		self.extracted_float_parts: set[int]=set()
		self.heading_offset=int(any(node.kind=='layout' and node.name.lower().rstrip('*') in ('chapter','part') for node in self.nodes))
		self.prepare_floats()
		self.prepare_math()

	def prepare_floats(self) -> None:
		"""Index float labels and contents before emitting converted figures."""
		following_labels: dict[int,int]={}
		for paragraph in self.nodes:
			if paragraph.kind!='layout':continue
			last_float: int | None=None
			for child in paragraph.children:
				if child.kind=='inset' and child.name in ('Float','Wrap'):last_float=id(child)
				elif child.kind=='text' and not child.value.strip():continue
				elif last_float is not None and (command:=_semantic_command(child)) is not None and command[0]=='label':
					following_labels[id(child)]=last_float
				else:last_float=None
		pending: list[tuple[Node,int | None]]=[(self.body,None)]
		while pending:
			node,owner=pending.pop()
			if id(node) in self.literal_descendants:
				pending.extend((child,None) for child in reversed(node.children));continue
			if node.kind=='layout' and node.name.lower().rstrip('*') in FRONT_MATTER:continue
			if node.kind=='inset' and node.name in ('Float','Wrap'):
				owner=id(node);self.float_captions[owner]=[];self.float_labels[owner]=[]
			elif node.kind=='inset' and node.name=='Caption' and owner is not None:
				self.float_captions[owner].append(node);self.extracted_float_parts.add(id(node))
			elif (command:=_semantic_command(node)) is not None and command[0]=='label' and (owner is not None or id(node) in following_labels):
				label_owner=following_labels.get(id(node),owner)
				assert label_owner is not None
				self.float_label(node,label_owner)
			elif node.kind=='inset' and node.name not in ('Text','Caption'):
				owner=None
			pending.extend((child,owner) for child in reversed(node.children))

	def float_label(self, node: Node, owner: int) -> bool:
		"""Find the label associated with a LyX floating environment.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.
		owner : int
			Object whose resource use is registered or being updated.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		command=_semantic_command(node)
		if command is None or command[0]!='label':return False
		if id(node) in self.extracted_float_parts:return True
		label=command[1]
		if not valid_label_name(label):
			self.findings.append(Diagnostic('warning','float-label',node.line,'Float label cannot be represented safely in Typst; retained in a comment.'))
			return False
		self.extracted_float_parts.add(id(node))
		if label not in self.float_labels[owner]:self.float_labels[owner].append(label)
		return True

	def floating_figure(self, node: Node) -> str:
		"""Convert a LyX float into the standard Typst figure structure.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		captions=self.float_captions[id(node)]
		caption='\n\n'.join(self.rendered[id(item)] for item in captions)
		if len(captions)>1:self.findings.append(Diagnostic('info','float-captions',node.line,'Multiple captions combined in the figure caption field.'))
		body=self.sequence(node)
		indented='\n'.join('\t'+line if line else '' for line in body.split('\n'))
		result='#figure(caption: '+_content_block(caption)+')[\n'+indented+'\n]'
		labels=self.float_labels[id(node)]
		if labels:result+=' <'+labels[0]+'>'
		if len(labels)>1:
			self.findings.append(Diagnostic('warning','float-label',node.line,'Additional float labels retained in a comment; TyX figures use one canonical label.'))
			result+=_comment('additional float labels','\n'.join(labels[1:]))
		return result

	def prepare_math(self) -> None:
		"""Collect math context needed while translating document formulas."""
		context: dict[str,MathMacro]={}
		pending: list[tuple[Node | None,dict[str,MathMacro] | None]]=[(self.body,None)]
		while pending:
			node,restore=pending.pop()
			if node is not None and id(node) in self.literal_descendants:
				pending.extend((child,None) for child in reversed(node.children));continue
			if node is None:
				assert restore is not None
				context=restore;continue
			if node.kind=='layout' and node.name.lower().rstrip('*') in FRONT_MATTER:continue
			if node.kind=='inset' and node.name not in ('Formula','FormulaMacro','ERT','Text','Argument','Flex','Foot','Marginal','Caption','Float','Wrap','Tabular','Note') and not self.structured_inset(node):continue
			if node.kind=='inset' and node.name=='Note':pending.append((None,dict(context)))
			pending.extend((child,None) for child in reversed(node.children))
			if node.kind!='inset':continue
			if node.name in ('Formula','FormulaMacro'):
				source=node.value+('\n' if node.value else '')+self.document.text[node.content_start:node.content_end]
			elif node.name=='ERT':
				source=_latex_source(node)
				if not re.match(r'^(?:\$|\\\[|\\\(|\\begin\{(?:equation|align|alignat|flalign|eqnarray|gather|multline|displaymath|math)\*?\}|\\(?:newcommand|renewcommand|providecommand|DeclareMathOperator|def|gdef)\b)',source):continue
			else:continue
			result=translate_math(source,macros=context)
			for item in result.diagnostics:
				line=node.line+item.line-1+(not bool(node.value))
				if node.name=='ERT':
					layouts=[child for child in node.children if child.kind=='layout']
					if layouts:
						layout=layouts[min(item.line-1,len(layouts)-1)]
						line=next((child.line for child in layout.children if child.kind in ('text','directive')),layout.line)
				self.findings.append(Diagnostic('warning' if item.severity=='error' else item.severity,item.code,line,item.message))
			if result.complete:
				context={macro.name:macro for macro in result.macros}
				self.math_results[id(node)]=result.code or (_comment('math macro definitions (expanded during import)',source) if node.name=='FormulaMacro' else '')
			else:self.math_results[id(node)]=_comment('untranslated math',self.document.raw(node))

	def deferred(self, node: Node, reason: str) -> str:
		"""Emit content that must follow its enclosing converted structure.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.
		reason : str
			Reason used by this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.findings.append(Diagnostic('info','deferred-import',node.line,reason))
		return _comment(reason,_comment_source(self.document,node))

	def text(self, node: Node, value: str) -> str:
		"""Convert a LyX text fragment into native Typst markup.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		parts: list[str]=[];position=0
		for match in INLINE_NATIVE.finditer(value):
			parts.append(_escape(value[position:match.start()]))
			if match[1] is None:parts.append('\\\\')
			elif match[1] in SPECIAL_CHARACTERS:parts.append(_escape(SPECIAL_CHARACTERS[match[1]]))
			else:
				self.findings.append(Diagnostic('info','deferred-import',node.line,'Unknown native special character retained in a comment.'))
				parts.append(_comment('special character',match[0]))
			position=match.end()
		parts.append(_escape(value[position:]))
		return ''.join(parts)

	def latex_image(self, node: Node) -> str | None:
		"""Translate a LaTeX image command into a Typst image call.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str | None
			Result of the operation, or None when no value is available.
		"""
		latex=_latex_source(node)
		match=re.fullmatch(r'\\includegraphics\*?(?:\[([^\]]*)\])?\{([^{}]+)\}',latex)
		if match is None:return None
		options=[];unknown=False
		for option in (match[1] or '').split(','):
			if not option.strip():continue
			dimension=re.fullmatch(r'\s*(width|height)\s*=\s*([0-9]*\.?[0-9]+)\s*(cm|mm|in|pt|em|ex|\\textwidth|\\linewidth|\\columnwidth)\s*',option)
			if dimension:
				unit=dimension[3]
				value=f'{float(dimension[2])*100:g}%' if unit.startswith('\\') else dimension[2]+unit
				options.append(dimension[1]+': '+value)
			else:unknown=True
		result='#image('+json.dumps(match[2],ensure_ascii=False)+(', '+', '.join(options) if options else '')+')'
		if unknown:
			self.findings.append(Diagnostic('warning','image-options',node.line,'Some LaTeX image options were not mapped; original command retained in a comment.'))
			result+=_comment('image options',latex)
		return result

	def sequence(self, node: Node) -> str:
		"""Convert a sequence of LyX nodes while preserving their order.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		parts: list[str]=[]
		previous_list=False
		for child in node.children:
			if child.kind=='inset' and child.name=='Argument':continue
			if id(child) in self.extracted_float_parts:continue
			value=self.rendered[id(child)]
			if not value:continue
			is_list=child.kind=='layout' and child.name.lower() in ('itemize','enumerate','description','labeling','definition','define')
			if child.kind=='block' and child.name=='deeper':
				parts.append('\n'+'\n'.join('  '+line if line else '  ' for line in value.split('\n')))
			else:
				parts.append(('\n' if is_list and previous_list else '\n\n')+value if parts else value)
				previous_list=is_list
		return ''.join(parts)

	def inline(self, node: Node) -> str:
		"""Convert inline LyX content and its nested insets.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		bold=italic=False
		chunks: list[str]=[]
		buffer: list[str]=[]
		def flush() -> None:
			"""Emit the buffered inline content in source order."""
			value=''.join(buffer);buffer.clear()
			match=re.fullmatch(r'(\s*)(.*?)(\s*)',value,flags=re.DOTALL)
			if match is None or not match[2]:chunks.append(value);return
			markers=('*' if bold else '')+('_' if italic else '')
			chunks.append(match[1]+markers+match[2]+markers[::-1]+match[3])
		for child_number,child in enumerate(node.children):
			if child.kind=='directive' and child.name in ('series','emph','shape'):
				flush()
				if child.name=='series':bold=child.value=='bold'
				elif child.name=='emph':italic=child.value in ('on','toggle')
				else:italic=child.value in ('italic','slanted')
			elif child.kind=='inset' and (child.name=='Argument' or id(child) in self.extracted_float_parts):continue
			else:
				value=self.rendered[id(child)]
				if value.startswith('@'):
					following=next((self.rendered[id(item)] for item in node.children[child_number+1:] if self.rendered[id(item)]),'')
					reference=REF.match(value+following)
					if reference is not None and reference.end()>len(value):value+='/**/'
				buffer.append(value)
		flush()
		return ''.join(chunks).strip()

	def structured_inset(self, node: Node) -> bool:
		"""Convert a content-bearing inset with nested arguments or body.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		return node.kind=='inset' and any(child.kind in ('layout','inset','block') for child in node.children)

	def custom(self, node: Node, name: str, body: str, *, arguments: tuple[str,...] | None=None) -> str:
		"""Preserve a custom environment as a generic Typst command.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.
		name : str
			Name of the requested item, field or resource.
		body : str
			Body content or syntax node being processed.
		arguments : tuple[str, ...] | None, optional
			Arguments supplied to the command or component.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		argument_nodes=list(node.children)
		if node.kind=='inset':
			argument_nodes=[item for child in node.children for item in (child.children if child.kind=='layout' and child.name.lower() in ('plain layout','standard') else (child,))]
		if arguments is None:arguments=tuple(self.rendered[id(child)] for child in argument_nodes if child.kind=='inset' and child.name=='Argument')
		identifier=_name(name)
		self.findings.append(Diagnostic('info','custom-environment',node.line,f'{name!r} retained as #{identifier}(...)[...]; no definition is generated.'))
		return '#'+identifier+'('+', '.join('['+argument+'\n]' for argument in arguments)+')[\n'+body+'\n]'

	def layout(self, node: Node) -> str:
		"""Convert one LyX paragraph layout into its Typst representation.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		name=node.name.lower()
		if name.rstrip('*') in FRONT_MATTER:return ''
		body=self.inline(node)
		if name in ('standard','plain layout'):return body
		if name=='printpythontex':return self.custom(node,'PrintPythonTeX',body)
		headings={'part':1,'chapter':1,**{name:level+self.heading_offset for name,level in (('section',1),('subsection',2),('subsubsection',3),('paragraph',4),('subparagraph',5))}}
		base=name.rstrip('*')
		if base in headings:return '='*headings[base]+' '+body
		if name in ('itemize','enumerate','description','labeling','definition','define'):
			if name in ('itemize','enumerate'):prefix='- ' if name=='itemize' else '+ '
			else:
				arguments=[self.rendered[id(child)] for child in node.children if child.kind=='inset' and child.name=='Argument']
				term,description=(arguments[0],body) if arguments else _definition_parts(body)
				body=term.rstrip(':')+': '+description
				prefix='/ '
			return prefix+body.replace('\n','\n  ')
		if name in ('quote','quotation'):return '#quote(block: true)[\n'+body+'\n]'
		return self.custom(node,node.name,body)

	def inset(self, node: Node) -> str:
		"""Dispatch a LyX inset to its content-specific conversion.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		name=node.name
		semantic=_semantic_command(node)
		if semantic is not None:
			if id(node) in self.extracted_float_parts:return ''
			kind,target=semantic
			if valid_label_name(target):
				if kind=='label':return '<'+target+'>'
				return '@'+target
			self.findings.append(Diagnostic('warning','invalid-label',node.line,'Label or reference cannot be represented safely in Typst; retained in a comment.'))
			return self.deferred(node,'invalid label or reference')
		if name in ('Formula','FormulaMacro'):return self.math_results.get(id(node)) or (_comment('math',self.document.raw(node)) if id(node) not in self.math_results else '')
		if name == 'ERT':return self._latex_inset(node)
		if name == 'Graphics':return self._graphics_inset(node)
		if name == 'External':return self._external_inset(node)
		body=self.sequence(node)
		environment = _INSET_ENVIRONMENTS.get(name)
		if environment is not None:return '#'+environment+'()[\n'+body+'\n]'
		if name in _BODY_INSETS:return body
		if name == 'Flex':return self._flex_inset(node, body)
		if name in ('Float','Wrap'):return self.floating_figure(node)
		if name == 'CommandInset':return self._command_inset(node)
		if name=='Quotes':return '“' if node.value.endswith('ld') else '”' if node.value.endswith('rd') else '"'
		if name=='space':return '\u00a0' if node.value=='~' else ' '
		if name in _LITERAL_INSETS:return _LITERAL_INSETS[name]
		if self.structured_inset(node):
			unmapped_properties: list[str]=[]
			for child in node.children:
				if child.kind!='payload' or not child.value.strip():continue
				parts=child.value.strip().split(None,1)
				if len(parts)==2 and _discard_inset_setting(name,parts[0],parts[1]):continue
				unmapped_properties.append(child.value.strip())
			if unmapped_properties:body=_comment('inset properties','\n'.join(unmapped_properties))+'\n'+body
			return self.custom(node,name+(' '+node.value if node.value else ''),body)
		return self.deferred(node,'unsupported inset '+name)

	def _latex_inset(self, node: Node) -> str:
		"""Convert embedded LaTeX, PythonTeX or an image command.

		Parameters
		----------
		node : Node
			Source inset to convert.

		Returns
		-------
		str
			Native Typst content or a source-preserving fallback.
		"""
		source = _latex_source(node)
		python_call=parse_pythontex(source)
		if python_call is not None:
			arguments=() if python_call.session is None else (_escape(python_call.session),)
			return self.custom(node,python_call.name,raw_python(python_call.code,block=python_call.name in BLOCK_INSETS),arguments=arguments)
		if _latex_front_matter(source):return ''
		if id(node) in self.math_results:return self.math_results[id(node)]
		image=self.latex_image(node)
		return image if image is not None else self.deferred(node,'LaTeX')

	def _graphics_inset(self, node: Node) -> str:
		"""Convert a graphics inset and retain meaningful unmapped options.

		Parameters
		----------
		node : Node
			Source inset to convert.

		Returns
		-------
		str
			Native Typst content or a source-preserving fallback.
		"""
		name = node.name
		properties=_properties(node);filename=properties.get('filename')
		if not filename:return self.deferred(node,'image without filename')
		options=[]
		for dimension in ('width','height'):
			value=properties.get(dimension,'')
			match=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(cm|mm|in|pt|em|ex|text%|col%|page%)',value)
			if match:
				unit=match[2];options.append(dimension+': '+match[1]+('%' if unit.endswith('%') else unit))
		mapped={'filename',*(option.split(':',1)[0] for option in options)}
		extra=[]
		for child in node.children:
			if child.kind!='payload' or not child.value.strip():continue
			parts=child.value.strip().split(None,1)
			key=parts[0];value=parts[1] if len(parts)>1 else ''
			if key not in mapped and not _discard_inset_setting(name,key,value):extra.append(child.value.strip())
		result='#image('+json.dumps(filename,ensure_ascii=False)+(', '+', '.join(options) if options else '')+')'
		if extra:
			self.findings.append(Diagnostic('warning','image-options',node.line,'Unmapped image options are retained in a compact comment.'))
			result+=_comment('image options','\n'.join(extra))
		return result

	def _external_inset(self, node: Node) -> str:
		"""Convert a supported external image or report its fallback.

		Parameters
		----------
		node : Node
			Source inset to convert.

		Returns
		-------
		str
			Native Typst content or a source-preserving fallback.
		"""
		properties=_properties(node);filename=properties.get('filename','');template=properties.get('template','').casefold()
		if filename and template=='tikz':
			target=re.sub(r'(?i)\.(?:pgf|tikz|tex)$','.svg',filename)
			if target!=filename:
				self.findings.append(Diagnostic('warning','external-image-format',node.line,f'TikZ asset expects SVG companion {target!r}; the source asset was not converted or verified.'))
				return '#image('+json.dumps(target,ensure_ascii=False)+')'+_comment('original TikZ asset',filename)
			return '#image('+json.dumps(filename,ensure_ascii=False)+')'
		if filename and re.search(r'(?i)\.(?:svg|png|jpe?g|gif|webp)$',filename):return '#image('+json.dumps(filename,ensure_ascii=False)+')'
		return self.deferred(node,'unsupported external asset')

	def _flex_inset(self, node: Node, body: str) -> str:
		"""Convert custom inline environments and Python code insets.

		Parameters
		----------
		node : Node
			Source inset to convert.
		body : str
			Converted content of this inset.

		Returns
		-------
		str
			Native Typst content or a source-preserving fallback.
		"""
		python_identifier=python_name(node.value)
		if python_identifier is not None:
			code='\n'.join(raw_python(part,block=python_identifier in BLOCK_INSETS) if isinstance(part,str) else self.rendered[id(part)] for part in literal_parts(node))
			if not code:code=raw_python('',block=python_identifier in BLOCK_INSETS)
			return self.custom(node,python_identifier,code)
		return self.custom(node,node.value,body)

	def _command_inset(self, node: Node) -> str:
		"""Convert outline or image commands with safe fallbacks.

		Parameters
		----------
		node : Node
			Source inset to convert.

		Returns
		-------
		str
			Native Typst content or a source-preserving fallback.
		"""
		if id(node) in self.extracted_float_parts:return ''
		properties=_properties(node);command=properties.get('LatexCommand',node.value)
		if command in ('tableofcontents','toc'):return '#outline()'
		if command in ('includegraphics','image') and properties.get('filename'):
			return '#image('+json.dumps(properties['filename'],ensure_ascii=False)+')'
		return self.deferred(node,'LaTeX command '+command)

	def table(self, node: Node) -> str:
		"""Convert LyX table cells into header, alignment and content tuples.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		rows=[[cell for cell in row.children if cell.kind=='table' and cell.name=='cell'] for row in node.children if row.kind=='table' and row.name=='row']
		if not rows:return self.deferred(node,'table without rows')
		match=re.search(r'\bcolumns="(\d+)"',node.value)
		declared=int(match[1]) if match and len(match[1])<6 else 0
		columns=max(declared,max(map(len,rows)))
		if not columns or columns>4096 or columns*len(rows)>1_000_000:return self.deferred(node,'unsupported table dimensions')
		if declared!=columns or any(len(row)!=columns for row in rows):
			self.findings.append(Diagnostic('warning','table-shape',node.line,'Table dimensions normalized to retain every cell; short rows are padded with empty cells.'))
		contents=[[_content_block(self.rendered[id(cell)]) for cell in row]+['[]']*(columns-len(row)) for row in rows]
		widths=','.join(['1fr']+['auto']*(columns-1))+(',' if columns==1 else '')
		alignment=','.join(['left']+['center']*(columns-1))+(',' if columns==1 else '')
		result=('#let widths = ('+widths+')\n'
			'#let alignment = ('+alignment+')\n'
			'#let header = table.header('+','.join(contents[0])+')\n'
			'#let contents = (\n'+''.join('\t'+', '.join(row)+',\n' for row in contents[1:])+')\n'
			'#table(columns:widths,align:alignment,header,..contents)')
		if any(match[1] in ('multicolumn','multirow') and match[2]!='0' for row in rows for cell in row for match in TABLE_ATTRIBUTE.finditer(cell.value)):
			self.findings.append(Diagnostic('info','table-spans-flattened',node.line,'Merged table cells imported as separate grid cells, retaining all stored contents.'))
		notes=_table_notes(node)
		if notes:
			self.findings.append(Diagnostic('warning','table-formatting',node.line,'Unfamiliar table properties are retained in a compact comment.'))
			result+=_comment('table properties',notes)
		return result

	def convert(self, node: Node) -> str:
		"""Convert the parsed LyX document into Typst source and diagnostics.

		Parameters
		----------
		node : Node
			Parsed syntax node to inspect or translate.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if id(node) in self.literal_descendants:
			return _escape(literal_body(self.document,node)) if node.kind=='inset' and node.name=='Argument' else ''
		if node.kind=='text':return self.text(node,node.value)
		if node.kind=='layout':return self.layout(node)
		if node.kind=='inset':return self.inset(node)
		if node.kind=='directive':
			if node.name=='backslash':return '\\\\'
			if node.name in ('SpecialChar','SpecialCharNoPassThru'):
				return self.text(node,'\\'+node.name+' '+node.value)
			if node.name in ('series','emph','shape','family','size','lang','color','align','noindent','indent','labelwidthstring','labelwidth','paragraph_spacing','numeric','noun','bar','change_unchanged'):return ''
			return self.deferred(node,'directive '+node.name)
		if node.kind=='table':
			if node.name=='lyxtabular':return self.table(node)
			if node.name in ('features','column'):return ''
			return self.sequence(node)
		if node.kind=='block':
			if node.name in ('body','deeper'):return self.sequence(node)
			return self.deferred(node,'unsupported block '+node.name)
		return ''


def import_lyx(document: LyXDocument) -> LyXImport:
	"""Convert native layout, image and math structure to editable Typst.

	Parameters
	----------
	document : LyXDocument
		Structurally valid UTF-8 native LyX document from the read-only parser.

	Returns
	-------
	LyXImport
		Typst text and findings. Custom environments are calls without generated
		definitions. No filesystem access or TeX evaluation occurs.

	Raises
	------
	ValueError
		The document has structural or encoding errors.
	"""
	if not document.valid:
		errors=[f'line {item.line}: {item.message}' for item in document.diagnostics if item.severity=='error']
		raise ValueError('Cannot import malformed LyX input.\n'+'\n'.join(errors[:5]))
	converter=_Converter(document)
	for node in reversed(converter.nodes):
		converter.rendered[id(node)]=converter.convert(node)
	warnings=''.join('// Import warning, line '+str(item.line)+': '+item.message.replace('\n',' ')+'\n' for item in converter.findings if item.severity=='warning')
	text='// Imported from LyX. Unsupported math and other LaTeX are retained as comments.\n'+warnings+'\n'+converter.rendered[id(converter.body)]+'\n'
	return LyXImport(text,tuple(converter.findings))
