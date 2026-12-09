"""Inspect native LyX structure without executing or converting its content."""
from __future__ import annotations
from dataclasses import dataclass, field
import gzip
import io
import re
import zlib
from typing import Literal
from tyx.core.lyx.model import Diagnostic, LyXDocument, Metadata, Node, Property


DEFAULT_LIMIT=64*1024*1024
VERIFIED_FORMATS=frozenset((544,620,643))
OPAQUE_BLOCKS=frozenset(('preamble','preamble_html','local_layout','modules','removed_modules','includeonly'))
BLOCKS=OPAQUE_BLOCKS|{'document','header','body','layout','inset','deeper'}
INSETS=frozenset('Text Formula FormulaMacro Graphics Float Caption CommandInset Flex ERT Foot Marginal Note Branch Tabular listings Listings Box External Include Newline Newpage Textbreak Separator space Quotes SpecialChar Info Index IndexPrint FloatList VSpace HSpace Script IPA IPADeco IPAChar Argument Newlabel Preview Phantom Wrap Counter TOC line rule'.split())
INLINE=frozenset('backslash SpecialChar SpecialCharNoPassThru family series shape size emph noun bar uuline uwave strikeout xout color lang numeric lyxadded lyxdeleted change_inserted change_deleted change_unchanged paragraph_spacing align noindent indent labelwidth appendix start_of_appendix noalign paragraph_extras numeric on off'.split())
COMMAND=re.compile(r'^\\([A-Za-z_]+)(?:[ \t]+(.*))?$')
TABLE_TAG=re.compile(r'^<(/?)(lyxtabular|row|cell|column|features)\b([^>]*)>\s*$')


class LyXReadError(ValueError):
	"""Input cannot be decompressed or exceeds the configured byte limit."""


@dataclass
class _Builder:
	kind: str
	name: str
	value: str
	start: int
	end: int
	line: int
	end_line: int
	content_start: int
	content_end: int
	closed: bool = True
	unknown: bool = False
	opaque: bool = False
	children: list[_Builder] = field(default_factory=list)


def _decode_source(data: bytes, max_bytes: int) -> tuple[str, str, bool, list[Diagnostic]]:
	"""Decode bounded plain or gzip-compressed LyX source.

	Parameters
	----------
	data : bytes
		Original input bytes.
	max_bytes : int
		Maximum compressed and decoded size.

	Returns
	-------
	tuple of str, str, bool and list of Diagnostic
		Text, encoding, compression flag and encoding diagnostics.
	"""
	if max_bytes<=0:raise ValueError('The byte limit must be positive.')
	if len(data)>max_bytes:raise LyXReadError('LyX input exceeds the byte limit.')
	compressed=data.startswith(b'\x1f\x8b')
	try:
		with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
			decoded=stream.read(max_bytes+1) if compressed else data
	except (OSError,EOFError,zlib.error) as error:
		raise LyXReadError(f'Invalid gzip-compressed LyX input: {error}') from error
	if len(decoded)>max_bytes:raise LyXReadError('Decompressed LyX input exceeds the byte limit.')
	findings: list[Diagnostic]=[]
	try:text=decoded.decode('utf-8');encoding='utf-8'
	except UnicodeDecodeError:
		text=decoded.decode('utf-8',errors='surrogateescape');encoding='utf-8-surrogateescape'
		findings.append(Diagnostic('error','invalid-encoding',0,'Source is not valid UTF-8; original bytes are retained. Legacy encoding conversion is not implemented.'))
	return text, encoding, compressed, findings


class _LyXParser:
	"""Own the mutable nesting stack during one native LyX parse."""

	def __init__(self, text: str, findings: list[Diagnostic]) -> None:
		"""Initialize source offsets and structural parsing state.

		Parameters
		----------
		text : str
			Decoded source retaining its original line endings.
		findings : list of Diagnostic
			Diagnostics accumulated during decoding and parsing.
		"""
		self.text, self.findings = text, findings
		self.lines=[match[0] for match in re.finditer(r'[^\r\n]*(?:\r\n|\r|\n|$)',self.text) if match[0]]
		self.root=_Builder('source','','',0,len(self.text),1,max(1,len(self.lines)),0,len(self.text))
		self.all_nodes=[self.root];self.stack=[self.root]
		self.format_number: int | None=None
		self.format_line=0

	def diagnostic(self,severity: Literal['error','warning','info'],code: str,line: int,message: str) -> None:
		"""Record a LyX parsing diagnostic at the specified source line.

		Parameters
		----------
		severity : Literal['error', 'warning', 'info']
			Severity used by this operation.
		code : str
			Source code to inspect, translate or render.
		line : int
			Source line or line number being processed.
		message : str
			User-facing or diagnostic message for the operation.
		"""
		self.findings.append(Diagnostic(severity,code,line,message))

	def append(self,kind: str,name: str,value: str,start: int,end: int,line: int,*,block: bool=False,unknown: bool=False,opaque: bool=False) -> _Builder:
		"""Append a source node and optionally push its nesting frame.

		Parameters
		----------
		kind : str
			Category identifying the source construct or requested operation.
		name : str
			Name of the requested item, field or resource.
		value : str
			Value to validate, assign or convert.
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.
		line : int
			Source line or line number being processed.
		block : bool, optional
			Indexed figure or command whose content is being processed.
		unknown : bool, optional
			Whether to enable unknown for this operation.
		opaque : bool, optional
			Whether to enable opaque for this operation.

		Returns
		-------
		_Builder
			Mutable node attached to the current nesting frame.
		"""
		node=_Builder(kind,name,value,start,end,line,line,end if block else start,end,not block,unknown,opaque)
		self.stack[-1].children.append(node);self.all_nodes.append(node)
		if block:self.stack.append(node)
		return node

	def close(self,kind: str,name: str,start: int,end: int,line: int) -> None:
		"""Close a nesting frame and diagnose missing or unmatched markers.

		Parameters
		----------
		kind : str
			Category identifying the source construct or requested operation.
		name : str
			Name of the requested item, field or resource.
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.
		line : int
			Source line or line number being processed.
		"""
		match=next((i for i in range(len(self.stack)-1,0,-1) if self.stack[i].kind==kind and self.stack[i].name==name),None)
		if match is None:
			self.diagnostic('error','unexpected-close',line,f'Unexpected closing marker for {name}.')
			self.append('unknown',name,self.text[start:end],start,end,line,unknown=True)
			return
		while len(self.stack)-1>match:
			missing=self.stack.pop();missing.end=missing.content_end=start;missing.end_line=max(missing.line,line-1)
			self.diagnostic('error','missing-close',missing.line,f'Missing closing marker for {missing.name}; retained up to line {line}.')
		node=self.stack.pop();node.content_end=start;node.end=end;node.end_line=line;node.closed=True

	def scan(self) -> None:
		"""Parse source lines in nesting and recognition order.
		"""
		offset=0
		for line_number,line in enumerate(self.lines,1):
			start=offset;offset+=len(line)
			literal=line.rstrip('\r\n')
			content=literal.removeprefix('\ufeff') if line_number==1 else literal
			top=self.stack[-1]
			if top.opaque:
				terminator='\\end_inset' if top.kind=='inset' else '\\end_'+top.name
				if content.rstrip(' \t')==terminator:self.close(top.kind,top.name,start,offset,line_number)
				else:self.append('payload','',literal,start,offset,line_number)
				continue
			command=COMMAND.fullmatch(content)
			if command:
				self._command(command[1], command[2] or '', start, offset, line_number)
				continue
			self._table_or_text(content, literal, start, offset, line_number)

	def _command(self, name: str, value: str, start: int, end: int, line_number: int) -> None:
		"""Handle document directives and structural opening/closing markers.

		Parameters
		----------
		name : str
			Directive name without its leading backslash.
		value : str
			Directive arguments as written in the source.
		start : int
			First source offset of this line.
		end : int
			Offset after this source line.
		line_number : int
			One-based source line number.
		"""
		top=self.stack[-1]
		if name=='lyxformat':
			if self.format_line:self.diagnostic('error','duplicate-format',line_number,'More than one document format marker.')
			else:
				self.format_line=line_number
				if re.fullmatch(r'[0-9]{1,9}',value.strip()):self.format_number=int(value.strip())
				else:self.diagnostic('error','invalid-format',line_number,'Expected an integer native LyX document format.')
			self.append('directive',name,value,start,end,line_number);return
		if name.startswith('begin_'):
			block_name=name[6:];kind='block';node_name=block_name;node_value=value
			if block_name=='document' and top is not self.root or block_name in ('header','body') and not (top.kind=='block' and top.name=='document'):
				self.diagnostic('error','invalid-context',line_number,f'Invalid parent for {block_name} envelope.')
			if block_name=='layout':
				kind='layout';node_name=value;node_value=''
				if not value:self.diagnostic('error','missing-name',line_number,'Paragraph layout has no name.')
				if top.kind=='layout':
					missing=self.stack.pop();missing.end=missing.content_end=start;missing.end_line=max(missing.line,line_number-1)
					self.diagnostic('error','missing-close',missing.line,'Missing end_layout before the next layout.')
				if self.stack[-1].name not in ('body','deeper') and self.stack[-1].kind!='inset':self.diagnostic('error','invalid-context',line_number,'Paragraph layout is outside body/inset content.')
			elif block_name=='inset':
				kind='inset';parts=value.split(None,1);node_name=parts[0] if parts else '';node_value=parts[1] if len(parts)>1 else ''
				if self.stack[-1].kind!='layout' and not (top.kind=='table' and top.name=='cell' and node_name=='Text'):
					self.diagnostic('error','invalid-context',line_number,'Inset is outside a paragraph layout or table text cell.')
			unknown=block_name not in BLOCKS or kind=='inset' and node_name not in INSETS
			if unknown:self.diagnostic('warning','unknown-construct',line_number,f'Unrecognized {kind} {node_name!r}; source retained without interpretation.')
			self.append(kind,node_name,node_value,start,end,line_number,block=True,unknown=unknown,opaque=block_name in OPAQUE_BLOCKS or kind=='inset' and node_name in ('Formula','FormulaMacro'))
			return
		if name.startswith('end_'):
			if value.strip():self.diagnostic('error','closing-arguments',line_number,'Closing marker has unexpected arguments.')
			block_name=name[4:]
			if block_name in ('layout','inset'):
				kind=block_name
				node_name=next((n.name for n in reversed(self.stack[1:]) if n.kind==kind),'')
			else:kind='block';node_name=block_name
			self.close(kind,node_name,start,end,line_number);return
		if name in ('branch','index') and top.name=='header':
			self.append('block',name,value,start,end,line_number,block=True);return
		inside_header=any(node.name=='header' and node.kind=='block' for node in self.stack)
		unknown=not inside_header and name not in INLINE
		if unknown:self.diagnostic('info','unknown-directive',line_number,f'Uninterpreted directive \\{name} retained.')
		self.append('directive',name,value,start,end,line_number,unknown=unknown);return

	def _table_or_text(self, content: str, literal: str, start: int, end: int, line_number: int) -> None:
		"""Recognize table markup or retain an ordinary source line.

		Parameters
		----------
		content : str
			Line text with an initial byte-order marker removed.
		literal : str
			Original line text without its line ending.
		start : int
			First source offset of this line.
		end : int
			Offset after this source line.
		line_number : int
			One-based source line number.
		"""
		top=self.stack[-1]
		tabular=False
		for ancestor in reversed(self.stack):
			if ancestor.kind=='layout':break
			if ancestor.kind=='inset':
				tabular=ancestor.name=='Tabular'
				break
		tag=TABLE_TAG.fullmatch(content.strip()) if tabular else None
		if tag:
			closing,name,value=tag.groups()
			if closing:self.close('table',name,start,end,line_number)
			else:
				parent={'lyxtabular':'Tabular','row':'lyxtabular','cell':'row','column':'lyxtabular','features':'lyxtabular'}[name]
				if top.name!=parent or top.kind!=('inset' if name=='lyxtabular' else 'table'):
					self.diagnostic('error','invalid-context',line_number,f'Invalid parent for table {name}.')
				self.append('table',name,value.strip(),start,end,line_number,block=name not in ('features','column'))
			return
		if tabular and content.lstrip().startswith('<'):
			self.diagnostic('warning','unknown-table-tag',line_number,'Unrecognized table markup retained as raw payload.')
		self.append('text' if top.kind=='layout' else 'payload','',literal,start,end,line_number)

	def finish(self) -> tuple[Node, Metadata]:
		"""Freeze the tree and collect document metadata.

		Returns
		-------
		tuple[Node, Metadata]
			Immutable source tree and document metadata.
		"""
		for missing in self.stack[1:]:
			missing.end=missing.content_end=len(self.text);missing.end_line=self.root.end_line
			self.diagnostic('error','missing-close',missing.line,f'Missing closing marker for {missing.name}.')
		frozen: dict[int,Node]={}
		for builder in reversed(self.all_nodes):
			frozen[id(builder)]=Node(builder.kind,builder.name,builder.value,builder.start,builder.end,builder.line,builder.end_line,builder.content_start,builder.content_end,builder.closed,builder.unknown,tuple(frozen[id(child)] for child in builder.children))
		tree=frozen[id(self.root)]
		header=self._validate_envelope(tree)
		metadata=self._metadata(header)
		if not metadata.values('textclass'):self.diagnostic('warning','missing-textclass',header.line if header else 1,'No document class declared; no default is substituted.')
		return tree, metadata

	def _validate_envelope(self, tree: Node) -> Node | None:
		"""Validate envelope structure and native format markers.

		Parameters
		----------
		tree : Node
			Frozen source tree to validate.

		Returns
		-------
		Node | None
			Document header when present, or None.
		"""
		for node in tree.children:
			if node.kind=='block' and node.name=='document' or node.kind=='directive' and node.name=='lyxformat':continue
			if node.kind=='payload' and (node.value.strip().lstrip('\ufeff').startswith('#') or not node.value.strip().lstrip('\ufeff')):continue
			self.diagnostic('error','outside-document',node.line,'Unexpected content outside the document envelope.')
		documents=[node for node in tree.children if node.kind=='block' and node.name=='document']
		if len(documents)!=1:self.diagnostic('error','document-envelope',1,'Expected exactly one top-level begin_document/end_document block.')
		document=documents[0] if documents else tree
		headers=[node for node in document.children if node.kind=='block' and node.name=='header']
		bodies=[node for node in document.children if node.kind=='block' and node.name=='body']
		if len(headers)!=1:self.diagnostic('error','header-envelope',1,'Expected exactly one direct document header.')
		if len(bodies)!=1:self.diagnostic('error','body-envelope',1,'Expected exactly one direct document body.')
		if headers and bodies and headers[0].start>bodies[0].start:self.diagnostic('error','header-order',headers[0].line,'Document header follows the body.')
		if not self.format_line:self.diagnostic('error','missing-format',1,'No native LyX document format marker found.')
		elif documents and self.format_line>=documents[0].line:self.diagnostic('error','format-order',self.format_line,'Native format marker must precede the document.')
		if self.format_number is not None and self.format_number not in VERIFIED_FORMATS:
			self.diagnostic('warning','unverified-format',self.format_line,f'Format {self.format_number} has not been verified by this inspector; no migration or semantic compatibility is assumed.')
		header=headers[0] if headers else None
		return header

	def _metadata(self, header: Node | None) -> Metadata:
		"""Extract document properties and uninterpreted header blocks.

		Parameters
		----------
		header : Node or None
			Document header, when present.

		Returns
		-------
		Metadata
			Document format, properties and uninterpreted header blocks.
		"""
		properties=tuple(Property(node.name,node.value,node.line) for node in header.children if node.kind=='directive') if header else ()
		def block_content(name: str) -> str:
			"""Read uninterpreted content from matching header blocks.

			Parameters
			----------
			name : str
				Name of the requested item, field or resource.

			Returns
			-------
			str
				Concatenated source content of matching header blocks.
			"""
			return ''.join(self.text[node.content_start:node.content_end] for node in header.children if node.kind=='block' and node.name==name) if header else ''
		modules=tuple(line.strip() for line in block_content('modules').splitlines() if line.strip() and not line.lstrip().startswith('#'))
		metadata=Metadata(self.format_number,properties,modules,block_content('preamble'),block_content('local_layout'))
		return metadata


def parse_lyx(data: bytes, *, max_bytes: int=DEFAULT_LIMIT) -> LyXDocument:
	"""Inspect plain or gzip-compressed native LyX bytes.

	Parameters
	----------
	data : bytes
		Unmodified file content.
	max_bytes : int, optional
		Maximum input and decompressed size, default 64 MiB.

	Returns
	-------
	LyXDocument
		Immutable source tree, metadata and structural/compatibility findings.

	Raises
	------
	LyXReadError
		Input is too large or its gzip stream is corrupt.
	ValueError
		The byte limit is not positive.

	Notes
	-----
	Recognized counters are compatibility evidence, not a promise of semantic
	import. Other counters are inspected with a warning, without migration.
	Legacy encodings are retained and diagnosed rather than guessed.
	"""
	text, encoding, compressed, findings = _decode_source(data, max_bytes)
	parser = _LyXParser(text, findings)
	parser.scan()
	tree, metadata = parser.finish()
	return LyXDocument(data, text, encoding, compressed, tree, metadata, tuple(findings))
