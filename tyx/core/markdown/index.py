"""Conservative Markdown source decoration without interpreting Typst syntax."""
from __future__ import annotations
from bisect import bisect_right
from dataclasses import dataclass
import re
from tyx.core.syntax import Index
from tyx.core.source_types import Span, Target

FENCE=re.compile(r' {0,3}(`{3,}|~{3,})(.*)$')
HEADING=re.compile(r' {0,3}(#{1,6})(?:[ \t]+(.*)|[ \t]*)$')
SETEXT=re.compile(r' {0,3}(=+|-+)[ \t]*$')
LIST=re.compile(r'( *)([-+*]|\d{1,9}[.)])([ \t]+)(?:\[[ xX]\][ \t]+)?')
LINK=re.compile(r'!?\[([^\]\n]*)\]\(')


@dataclass(frozen=True)
class MarkdownList:
	marker: Span
	start: int
	end: int
	body: int


class MarkdownIndex(Index):
	emphasis_toggle=False

	"""Index source spans for decoration, outline navigation and spelling.

	Parameters
	----------
	source : str
		Unchanged Markdown text with normalized line endings.
	"""
	def __init__(self, source: str) -> None:
		"""Initialize the markdown index.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		"""
		super().__init__('')
		self.source=source
		self.markers: list[Span]=[];self.links: list[Span]=[];self.strikes: list[Span]=[]
		self.markdown_lists: list[MarkdownList]=[]
		self.images: list[Span]=[]
		excluded = self._scan_blocks()
		self._scan_inline_code(excluded)
		self._scan_links(excluded)
		self._scan_emphasis(excluded)
		self._scan_ranges(excluded)

	def _scan_blocks(self) -> list[tuple[int, int]]:
		"""Index block structure and return ranges hidden from inline parsing.

		Returns
		-------
		list of tuple of int
			Block ranges excluded from subsequent inline scans.
		"""
		source = self.source
		excluded: list[tuple[int, int]] = []
		lines=list(re.finditer(r'[^\n]+\n?|\n',source));fence: tuple[str,int,int] | None=None
		previous: tuple[int,int,str] | None=None;list_context=False;list_body=0
		for line in lines:
			text=line[0].rstrip('\n');a=line.start();end=line.end()
			quote=re.match(r'(?: {0,3}>[ \t]?)+',text)
			prefix=quote.end() if quote else 0;content=text[prefix:]
			if fence is not None:
				if re.fullmatch(r' {0,3}'+re.escape(fence[0])+r'{'+str(fence[1])+r',}[ \t]*',content):
					self.raw.append(Span(fence[2],end,'raw_block'));excluded.append((fence[2],end));fence=None
				previous=None;continue
			opening=FENCE.fullmatch(content)
			if opening and not (opening[1][0]=='`' and '`' in opening[2]):
				fence=(opening[1][0],len(opening[1]),a);previous=None;continue
			indent=len(text)-len(text.lstrip(' \t'));columns=len(text[:indent].expandtabs(4))
			if columns>=4 and not quote and not (list_context and (LIST.match(content) or columns<list_body+4)):
				self.raw.append(Span(a,end,'raw_block'));excluded.append((a,end));previous=None;continue
			if quote:self.markers.append(Span(a,a+prefix,'quote'))
			heading=HEADING.fullmatch(content)
			underline=SETEXT.fullmatch(content)
			item=LIST.match(content)
			if heading:
				title=re.sub(r'[ \t]+#+[ \t]*$','',heading[2] or '').strip()
				self.add_heading(a,end,len(heading[1]),title);previous=None;list_context=False
			elif underline and previous is not None and previous[2].strip():
				self.add_heading(previous[0],end,1 if underline[1][0]=='=' else 2,previous[2].strip());previous=None
			elif item:
				list_marker=Span(a+prefix+item.start(2),a+prefix+item.end(2),'list_marker')
				self.markers.append(list_marker);self.markdown_lists.append(MarkdownList(list_marker,a,end,a+prefix+item.end()));list_context=True;list_body=len(content[:item.end()].expandtabs(4))
				if item.end()>item.end(3):
					checkbox=a+prefix+item.end(3)
					self.markers.append(Span(checkbox,checkbox+3,'list_marker'));excluded.append((checkbox,checkbox+3))
				previous=None
			elif re.fullmatch(r' {0,3}(?:\*[ \t]*){3,}| {0,3}(?:-[ \t]*){3,}| {0,3}(?:_[ \t]*){3,}',content):
				self.markers.append(Span(a,end,'rule'));previous=None
			else:
				previous=(a,end,content) if content.strip() else None
				if content.strip() and not content.startswith((' ','\t')):list_context=False
		if fence is not None:
			self.raw.append(Span(fence[2],len(source),'raw_block'));excluded.append((fence[2],len(source)))
		return excluded

	def _scan_inline_code(self, excluded: list[tuple[int, int]]) -> None:
		"""Index inline code and comments before inline formatting.

		Parameters
		----------
		excluded : list of tuple of int
			Protected source intervals, extended by this parsing phase.
		"""
		source = self.source
		masked=self.mask(source,excluded)
		runs=list(re.finditer(r'<!--|`+',masked));by_length: dict[int,list[int]]={}
		for number,run in enumerate(runs):
			if run[0].startswith('`'):by_length.setdefault(len(run[0]),[]).append(number)
		covered=0
		for number,run in enumerate(runs):
			if run.start()<covered or self.escaped(source,run.start()):continue
			if run[0]=='<!--':
				closing=masked.find('-->',run.end());end=len(source) if closing<0 else closing+3
				self.comments.append(Span(run.start(),end,'comment'));excluded.append((run.start(),end));covered=end
				continue
			positions=by_length[len(run[0])];next_run=bisect_right(positions,number)
			if next_run<len(positions):
				end=runs[positions[next_run]].end();self.raw.append(Span(run.start(),end,'raw_inline'))
				excluded.append((run.start(),end));covered=end

	def _scan_links(self, excluded: list[tuple[int, int]]) -> None:
		"""Index direct and reference images together with link destinations.

		Parameters
		----------
		excluded : list of tuple of int
			Protected source intervals, extended by this parsing phase.
		"""
		source = self.source
		masked=self.mask(source,excluded)
		parentheses: dict[int,int]={};stack: list[int]=[]
		for token in re.finditer(r'\\.|[()\n]',masked):
			if token[0]=='\n':stack.clear()
			elif token[0]=='(':stack.append(token.start())
			elif token[0]==')' and stack:parentheses[stack.pop()]=token.end()
		for match in LINK.finditer(masked):
			if self.escaped(source,match.start()):continue
			link_end=parentheses.get(match.end()-1)
			if link_end is not None:
				self.links.append(Span(match.start(),link_end,'link'));excluded.append((match.end()-1,link_end))
				if match[0].startswith('!'):
					destination=self.image_destination(source[match.end():link_end-1])
					self.images.append(Span(match.start(),link_end,'image',destination))
		definitions: dict[str,str]={}
		for match in re.finditer(r'^ {0,3}\[[^\]\n]+\]:[ \t]*\S+[^\n]*',masked,re.MULTILINE):
			self.links.append(Span(match.start(),match.end(),'link'));excluded.append((match.start(),match.end()))
			definition=re.match(r' {0,3}\[([^\]]+)\]:[ \t]*(.*)',match[0])
			if definition:definitions[' '.join(definition[1].split()).casefold()]=self.image_destination(definition[2])
		for match in re.finditer(r'!\[([^\]\n]*)\](?:\[([^\]\n]*)\])?(?!\()',masked):
			if self.escaped(source,match.start()):continue
			key=' '.join((match[2] or match[1]).split()).casefold()
			if key in definitions:self.images.append(Span(match.start(),match.end(),'image',definitions[key]))
		self.images.sort(key=lambda span:span.start)

	def _scan_emphasis(self, excluded: list[tuple[int, int]]) -> None:
		"""Index emphasis and strikethrough outside protected content.

		Parameters
		----------
		excluded : list of tuple of int
			Protected source intervals, extended by this parsing phase.
		"""
		source = self.source
		masked=self.mask(source,excluded)
		for marker in ('***','___','**','__','*','_'):
			escaped=re.escape(marker);boundary=r'\w\\_' if marker[0]=='_' else r'\\*'
			pattern=re.compile(r'(?<!['+boundary+'])'+escaped+r'(?=\S)(.+?)(?<=\S)'+escaped+r'(?!['+(r'\w_' if marker[0]=='_' else r'*')+'])')
			delimiters: list[tuple[int,int]]=[]
			for match in pattern.finditer(masked):
				start=match.start()+len(marker);end=match.end()-len(marker)
				if len(marker)>=2:self.formatting.append(Span(start,end,'strong'))
				if len(marker)%2:self.formatting.append(Span(start,end,'emph'))
				delimiters.extend(((match.start(),start),(end,match.end())))
			masked=self.mask(masked,delimiters);excluded.extend(delimiters)
		for match in re.finditer(r'(?<![\\~])~~(?=\S)(.+?)(?<=\S)~~(?!~)',masked):self.strikes.append(Span(match.start()+2,match.end()-2,'strike'))

	def _scan_ranges(self, excluded: list[tuple[int, int]]) -> None:
		"""Resolve protected decorations and construct prose ranges.

		Parameters
		----------
		excluded : list of tuple of int
			Protected source intervals, extended by this parsing phase.
		"""
		source = self.source
		# Code and comments override any block decoration found inside them.
		protected=sorted((span.start,span.end) for span in (*self.raw,*self.comments))
		starts=[a for a,b in protected]
		def protected_at(position: int) -> bool:
			"""Return the protected at for the init.

			Parameters
			----------
			position : int
				Position at which the operation applies.

			Returns
			-------
			bool
				The protected at for the init.
			"""
			i=bisect_right(starts,position)-1
			return i>=0 and position<protected[i][1]
		self.headings=[span for span in self.headings if not protected_at(span.start)]
		heading_spans=set(self.headings)
		self.targets=[target for target in self.targets if target.span in heading_spans]
		self.markers=[span for span in self.markers if not protected_at(span.start)]
		self.markdown_lists=[item for item in self.markdown_lists if not protected_at(item.marker.start)]
		merged: list[tuple[int,int]]=[]
		for a,b in sorted(excluded):
			if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
			else:merged.append((a,b))
		start=0;self.prose_ranges=[]
		for a,b in merged:
			if start<a:self.prose_ranges.append(Span(start,a,'prose'))
			start=max(start,b)
		if start<len(source):self.prose_ranges.append(Span(start,len(source),'prose'))

	def add_heading(self, start: int, end: int, level: int, title: str) -> None:
		"""Record a Markdown heading and its source range.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.
		level : int
			Level used by this operation.
		title : str
			Title shown for the dialog, document or navigation item.
		"""
		span=Span(start,end,'heading',title);self.headings.append(span)
		self.targets.append(Target(span,None,title));self.heading_info[start]=(level,title)

	@staticmethod
	def escaped(source: str, position: int) -> bool:
		"""Report whether a Markdown character is escaped by a backslash.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		position : int
			Position at which the operation applies.

		Returns
		-------
		bool
			Whether a Markdown character is escaped by a backslash.
		"""
		count=0;position-=1
		while position>=0 and source[position]=='\\':count+=1;position-=1
		return count%2==1

	@staticmethod
	def mask(source: str, intervals: list[tuple[int,int]]) -> str:
		"""Hide protected Markdown ranges from later inline scanning.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		intervals : list[tuple[int, int]]
			Half-open source intervals affected by the operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		chars=list(source)
		for a,b in intervals:
			chars[a:b]=['\n' if char=='\n' else ' ' for char in source[a:b]]
		return ''.join(chars)

	@staticmethod
	def image_destination(value: str) -> str:
		"""Extract a Markdown destination, omitting its optional title.

		Parameters
		----------
		value : str
			Destination and optional quoted title.

		Returns
		-------
		str
			Unescaped destination.
		"""
		value=value.strip()
		if value.startswith('<') and '>' in value:value=value[1:value.index('>')]
		else:value=re.split(r'\s+[\"\'(]',value,maxsplit=1)[0]
		return re.sub(r'\\([!"#$%&\'()*+,./:;<=>?@\[\]\\^_`{|}~-])',r'\1',value)
