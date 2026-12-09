"""Linked, multi-file Markdown help with a hierarchical navigation outline."""
from __future__ import annotations
from typing import Any, Iterator, NamedTuple, TYPE_CHECKING

if TYPE_CHECKING:
	import pathlib
	import tyx.ui.app


from tyx.ui.markdown.basic import MarkdownRenderer, HelpSection, sections, heading_slug, LINK, INLINE, HEADING

from tyx.ui.icons import IconButton

from importlib.resources import files
import posixpath
import re
import tkinter as tk
from tkinter import ttk
from urllib.parse import unquote, urlsplit
import webbrowser
from tyx.ui.editor.colors import text_options


class HelpNavigation(NamedTuple):
	page: str
	title: str
	headings: list[HelpSection]
	children: list[HelpNavigation]


class HelpBook:
	"""Read bundled Markdown paths identically from source and a Python archive.

	Parameters
	----------
	root : pathlib.Path or importlib.resources.abc.Traversable, optional
		Documentation root; omitted values use bundled package resources.
	"""

	def __init__(self, root: pathlib.Path|None=None) -> None:
		"""Initialize the help book.

		Parameters
		----------
		root : pathlib.Path | None, optional
			Root directory or owning application for this operation.
		"""
		self.root = root if root is not None else files('tyx').joinpath('docs')

	def resolve(self, current: str, target: str) -> tuple[str, str]:
		"""Resolve the help book.

		Parameters
		----------
		current : str
			Current used by this operation.
		target : str
			Destination or indexed target for the operation.

		Returns
		-------
		tuple[str, str]
			Collected values in the order and structure defined by this
			operation.
		"""
		link = urlsplit(target)
		if link.scheme or link.netloc:
			raise ValueError('This link is outside the bundled instructions.')
		decoded=unquote(link.path)
		if '\\' in decoded or any(ord(char)<32 for char in decoded):raise ValueError('Invalid documentation path.')
		path = posixpath.normpath(posixpath.join(posixpath.dirname(current), decoded)) if link.path else current
		if path.startswith(('/', '../')) or path == '..' or not path.endswith('.md'):
			raise ValueError('The documentation link must point to a Markdown file in the help folder.')
		return path, unquote(link.fragment)

	def read(self, path: str) -> str:
		"""Read the help book.

		Parameters
		----------
		path : str
			Filesystem path of the file or directory being processed.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.root.joinpath(*path.split('/')).read_text(encoding='utf-8')

	def navigation(self, page: str='instructions.md', seen: set[str] | None=None) -> HelpNavigation | None:
		"""Nest pages using ordinary Markdown list links; ignore cycles/back links.

		Parameters
		----------
		page : str, optional
			Help document path relative to the bundled documentation root.
			Defaults to ``'instructions.md'``.
		seen : set of str, optional
			Already visited help paths used to break recursive links.

		Returns
		-------
		HelpNavigation or None
			Page path, title, heading list and child navigation trees; no value
			for an already visited page.
		"""
		seen = set() if seen is None else seen
		if page in seen:
			return None
		seen.add(page)
		markdown = self.read(page)
		headings = list(sections(markdown))
		title = headings[0].title if headings else posixpath.basename(page)
		children = []
		fenced = False
		for line in markdown.splitlines():
			if line.startswith('```'):
				fenced = not fenced
				continue
			match = re.match(r'^\s*[-*+]\s+(.+)$', line) if not fenced else None
			link = LINK.fullmatch(match[1]) if match else None
			if link:
				try:
					path, fragment = self.resolve(page, link[2])
					if not fragment:
						child = self.navigation(path, seen)
						if child: children.append(child)
				except (ValueError, OSError):
					continue
		return HelpNavigation(page, title, headings, children)


class MarkdownWindow(tk.Toplevel):
	shortcut_context = 'help'

	def __init__(self, app: tyx.ui.app.Application, book: HelpBook | None=None) -> None:
		"""Initialize the markdown window.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		book : HelpBook | None, optional
			Book used by this operation.
		"""
		super().__init__(app)
		from tyx.ui.themes.surfaces import register_surface
		register_surface(self)
		self.book = book or HelpBook()
		self.current_page = None
		self.history = []
		self.history_index = -1
		self.anchors = {}
		self.node_targets = {}
		self.page_nodes = {}
		self.selecting = False
		self.links = {}
		self.title('TyX — Instructions')
		self.geometry('980x680')
		self.minsize(650, 400)
		self.transient(app)
		toolbar = ttk.Frame(self, padding=3)
		toolbar.pack(fill='x')
		self.back_button = IconButton(toolbar, text='Back', command=self.back)
		self.back_button.pack(side='left')
		self.forward_button = IconButton(toolbar, text='Forward', command=self.forward)
		self.forward_button.pack(side='left', padx=3)
		IconButton(toolbar, text='Contents', command=lambda: self.open_page('instructions.md')).pack(side='left')
		panes = ttk.Panedwindow(self, orient='horizontal')
		panes.pack(fill='both', expand=True)
		outline = ttk.Frame(panes)
		page = ttk.Frame(panes)
		panes.add(outline, weight=1)
		panes.add(page, weight=3)
		self.tree = ttk.Treeview(outline, show='tree', selectmode='browse')
		scroll = ttk.Scrollbar(outline, command=self.tree.yview)
		scroll.pack(side='right', fill='y')
		self.tree.configure(yscrollcommand=scroll.set)
		self.tree.column('#0', width=240, minwidth=120)
		self.tree.pack(fill='both', expand=True)
		self.text = tk.Text(page, wrap='word', padx=14, pady=8, borderwidth=0, **text_options(page))
		scroll = ttk.Scrollbar(page, command=self.text.yview)
		scroll.pack(side='right', fill='y')
		self.text.pack(fill='both', expand=True)
		self.text.configure(yscrollcommand=scroll.set)
		self.renderer=MarkdownRenderer(self.text,self.follow)
		self.fonts=self.renderer.fonts
		self.message = tk.StringVar(self)
		footer = ttk.Frame(self, padding=3)
		footer.pack(fill='x')
		ttk.Label(footer, textvariable=self.message, anchor='w').pack(side='left', fill='x', expand=True)
		IconButton(footer, text='Close', command=self.destroy).pack(side='right')
		self.add_navigation('', self.book.navigation())
		self.tree.bind('<<TreeviewSelect>>', self.select_section)
		self.open_page('instructions.md')
		app.shortcuts.install(self.text)

	def add_navigation(self, parent: str, node: tuple[str, str, list[HelpSection], list[tuple[str, str, list[HelpSection], list[Any]]]]) -> None:
		"""Add the navigation.

		Parameters
		----------
		parent : str
			Parent widget or controller that owns the created resource.
		node : tuple[str, str, list[HelpSection], list[tuple[str, str, list[HelpSection], list[object]]]]
			Parsed syntax node to inspect or translate.
		"""
		if node is None:
			return
		page, title, headings, children = node
		root = self.tree.insert(parent, 'end', text=title, open=True)
		self.node_targets[root] = page, ''
		self.page_nodes[page] = root
		stack = [(0, root)]
		for i, heading in enumerate(headings):
			if i == 0 and heading.level == 1:
				continue
			while stack[-1][0] >= heading.level:
				stack.pop()
			item = self.tree.insert(stack[-1][1], 'end', text=heading.title, open=True)
			self.node_targets[item] = page, heading.anchor
			stack.append((heading.level, item))
		for child in children:
			self.add_navigation(root, child)

	def select_section(self, event: tk.Event | None=None) -> None:
		"""Select the section.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.selecting:
			return
		selection = self.tree.selection()
		if selection:
			page, fragment = self.node_targets[selection[0]]
			if (page, fragment) != self.history[self.history_index][:2]:
				self.open_page(page, fragment)

	def open_page(self, page: str, fragment: str='', history: bool=True) -> bool:
		"""Open the page.

		Parameters
		----------
		page : str
			Page number or page object to display or inspect.
		fragment : str, optional
			Fragment used by this operation.
		history : bool, optional
			Whether to enable history for this operation.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		try:
			markdown = self.book.read(page)
		except (OSError, ValueError) as error:
			self.message.set(f'Cannot open documentation: {error}')
			return False
		if history:
			if self.history_index >= 0:
				current = self.history[self.history_index]
				self.history[self.history_index] = current[0], current[1], self.text.yview()[0]
			self.history = self.history[:self.history_index+1]
			self.history.append((page, fragment, 0.0))
			self.history_index += 1
		self.current_page = page
		self.render(markdown)
		self.text.configure(state='disabled')
		self.text.yview_moveto(0)
		self.message.set(page)
		if fragment:
			if fragment in self.anchors:
				self.text.see(self.anchors[fragment])
			else:
				self.message.set(f'Heading not found: {fragment}')
		self.back_button.state(['!disabled' if self.history_index > 0 else 'disabled'])
		self.forward_button.state(['!disabled' if self.history_index+1 < len(self.history) else 'disabled'])
		node = next((node for node, target in self.node_targets.items() if target == (page, fragment)), self.page_nodes.get(page))
		if node:
			self.selecting = True
			self.tree.selection_set(node)
			self.tree.see(node)
			self.selecting = False
		return True

	def back(self) -> None:
		"""Navigate to the previous help-page history entry."""
		self.move_history(-1)

	def forward(self) -> None:
		"""Navigate to the next help-page history entry."""
		self.move_history(1)

	def move_history(self, direction: int) -> None:
		"""Move the history.

		Parameters
		----------
		direction : int
			Direction of traversal, movement or replay.
		"""
		index = self.history_index+direction
		if not 0 <= index < len(self.history):
			return
		current = self.history[self.history_index]
		self.history[self.history_index] = current[0], current[1], self.text.yview()[0]
		previous_index=self.history_index
		self.history_index = index
		page, fragment, position = self.history[index]
		if not self.open_page(page, fragment, history=False):
			self.history_index=previous_index;return
		self.text.yview_moveto(position)

	def follow(self, target: str) -> None:
		"""Follow the markdown window.

		Parameters
		----------
		target : str
			Destination or indexed target for the operation.
		"""
		try:
			if urlsplit(target).scheme in ('http', 'https', 'mailto'):
				if not webbrowser.open(target):self.message.set('No web browser could open this link.')
				return
			page, fragment = self.book.resolve(self.current_page, target)
		except (ValueError,OSError,webbrowser.Error) as error:
			self.message.set(str(error))
			return
		self.open_page(page, fragment)

	def render(self, markdown: str) -> None:
		"""Render the markdown window.

		Parameters
		----------
		markdown : str
			Markdown used by this operation.
		"""
		self.renderer.render(markdown)
		self.anchors=self.renderer.anchors
		self.links=self.renderer.links

	def destroy(self) -> None:
		"""Destroy the markdown window and release its resources."""
		super().destroy()
		self.fonts.clear()
