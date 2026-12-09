"""Basic read-only Markdown rendering shared by reports and bundled help."""
from __future__ import annotations
from typing import Callable, Iterator
from dataclasses import dataclass
import re
import tkinter as tk
from tkinter.font import Font
from tyx.ui.editor.colors import palette
from tyx.ui.editor.tabulation import apply_tabs


LINK = re.compile(r'\[([^\]]+)\]\(([^\s)]+)(?:\s+"[^"]*")?\)')
INLINE = re.compile(r'(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^\s)]+(?:\s+"[^"]*")?\))')
HEADING = re.compile(r'^(#{1,6})\s+(.+?)\s*#*\s*$')


def heading_slug(title: str) -> str:
	"""Use familiar Markdown heading fragments, including non-ASCII letters.

	Parameters
	----------
	title : str
		Heading or window title to display.

	Returns
	-------
	str
		Normalized Markdown heading fragment.
	"""
	return re.sub(r'\s+', '-', re.sub(r'[^\w\s-]', '', title.lower().strip()))


@dataclass(frozen=True)
class HelpSection:
	level: int
	title: str
	anchor: str


def sections(markdown: str) -> Iterator[HelpSection]:
	"""Return the sections for the basic.

	Parameters
	----------
	markdown : str
		Markdown used by this operation.

	Yields
	------
	HelpSection
		The sections for the basic.
	"""
	fenced = False
	seen = {}
	for line in markdown.splitlines():
		if line.startswith('```'):
			fenced = not fenced
			continue
		match = HEADING.match(line) if not fenced else None
		if match:
			slug = heading_slug(match[2])
			count = seen.get(slug, 0)
			seen[slug] = count+1
			yield HelpSection(len(match[1]), match[2], slug+(f'-{count}' if count else ''))


class MarkdownRenderer:
	def __init__(self, text: tk.Text, follow: Callable[[str],None] | None=None) -> None:
		"""Initialize the markdown renderer.

		Parameters
		----------
		text : tk.Text
			Text to inspect, display or transform.
		follow : Callable[[str], None] | None, optional
			Follow used by this operation.
		"""
		self.text=text
		self.follow=follow or (lambda target: None)
		self.links={}
		self.anchors={}
		self.fonts = []
		for tag, size, weight, family in [('h1', 20, 'bold', 'TkDefaultFont'), ('h2', 15, 'bold', 'TkDefaultFont'), ('h3', 12, 'bold', 'TkDefaultFont'), ('strong', 10, 'bold', 'TkDefaultFont'), ('code', 10, 'normal', 'TkFixedFont')]:
			font = Font(self.text, font=family)
			font.configure(size=size, weight=weight)
			self.fonts.append(font)
			self.text.tag_configure(tag, font=font, foreground=palette(self.text)['headings' if tag.startswith('h') else 'foreground'], spacing1=6 if tag.startswith('h') else 0, spacing3=4 if tag.startswith('h') else 0)
		self.text.tag_configure('code', background=palette(self.text)['help_code_background'])
		self.text.tag_configure('list', lmargin1=10, lmargin2=25)
		apply_tabs(self.text)

	def inline(self, line: str, tags: tuple[str, ...]=()) -> None:
		"""Insert inline Markdown with its emphasis and link formatting.

		Parameters
		----------
		line : str
			Source line or line number being processed.
		tags : tuple[str, ...], optional
			Tags used by this operation.
		"""
		for piece in INLINE.split(line):
			if piece.startswith('`') and piece.endswith('`'):
				self.text.insert('end', piece[1:-1], (*tags, 'code'))
			elif piece.startswith('**') and piece.endswith('**'):
				self.text.insert('end', piece[2:-2], (*tags, 'strong'))
			elif (link := LINK.fullmatch(piece)) is not None:
				tag = 'link_'+str(len(self.links))
				self.links[tag] = link[2]
				self.text.tag_configure(tag, foreground=palette(self.text)['help_link'], underline=True)
				self.text.tag_bind(tag, '<Button-1>', lambda e, target=link[2]: self.follow(target))
				self.text.tag_bind(tag, '<Enter>', lambda e: self.text.configure(cursor='hand2'))
				self.text.tag_bind(tag, '<Leave>', lambda e: self.text.configure(cursor='xterm'))
				self.text.insert('end', link[1], (*tags, tag))
			else:
				self.text.insert('end', piece, tags)

	def render(self, markdown: str) -> None:
		"""Render the markdown renderer.

		Parameters
		----------
		markdown : str
			Markdown used by this operation.
		"""
		self.text.configure(state='normal')
		self.text.delete('1.0', 'end')
		for tag in self.links:
			self.text.tag_delete(tag)
		for mark in self.anchors.values():
			self.text.mark_unset(mark)
		self.links = {}
		self.anchors = {}
		headings = iter(sections(markdown))
		fenced = False
		for line in markdown.splitlines():
			if line.startswith('```'):
				fenced = not fenced
				continue
			if fenced:
				self.text.insert('end', line+'\n', 'code')
				continue
			heading = HEADING.match(line)
			if heading:
				section = next(headings)
				mark = 'heading_'+str(len(self.anchors))
				self.text.mark_set(mark, 'end-1c')
				self.text.mark_gravity(mark, 'left')
				self.anchors[section.anchor] = mark
				self.inline(heading[2], ('h'+str(min(3, len(heading[1]))),))
				self.text.insert('end', '\n')
				continue
			tags = ()
			if line.startswith('- '):
				line = '• '+line[2:]
				tags = ('list',)
			self.inline(line, tags)
			self.text.insert('end', '\n')

