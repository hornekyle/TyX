"""Offline LaTeX, Typst emoji and label completion for editable text."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.editor.editing import ComponentController


import json
import re
import tkinter as tk
import unicodedata
from functools import lru_cache
from importlib.resources import files
from tkinter import ttk


@lru_cache(maxsize=1)
def symbols() -> dict[str, str]:
	"""Return the bundled Julia REPL LaTeX symbol mapping.

	Returns
	-------
	dict of str to str
		Backslash commands mapped to their Unicode replacement strings.
	"""
	return json.loads(files("tyx").joinpath("assets/latex_symbols.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def emoji_symbols() -> dict[str, str]:
	"""Load Typst emoji names and their Unicode strings once per process.

	Returns
	-------
	dict of str to str
		Colon-prefixed Typst names, including dotted variants and aliases.
	"""
	return json.loads(files('tyx').joinpath('assets/emoji_symbols.json').read_text(encoding='utf-8'))


def emoji_before_cursor(text: str) -> str | None:
	"""Find a colon-prefixed Typst emoji name immediately before the cursor.

	Parameters
	----------
	text : str
		Current line up to the insertion cursor.

	Returns
	-------
	str or None
		Emoji prefix outside identifiers, escaped colons and reference names.
	"""
	match = re.search(r'(?<![\w\\:@./-])(:[A-Za-z][A-Za-z.]*)$', text)
	return match[1] if match else None


def command_before_cursor(text: str) -> str | None:
	"""Find an unescaped backslash command with at least one following character.

	Parameters
	----------
	text : str
		Text immediately before the insertion cursor, excluding later
		editor content.

	Returns
	-------
	str or None
		Unescaped backslash command immediately before the insertion
		cursor.
	"""
	match = re.search(r"(\\+)([^\\\s$]+)$", text)
	if match and len(match[1]) % 2:
		return "\\" + match[2]
	return None


def matching_symbols(command: str) -> tuple[tuple[str, str], ...]:
	"""Return the matching symbols for the completion.

	Parameters
	----------
	command : str
		Command name, callback or source command to process.

	Returns
	-------
	tuple[tuple[str, str], ...]
		The matching symbols for the completion.
	"""
	return tuple((name, value) for name, value in symbols().items() if name.startswith(command))


class LatexCompletion:
	"""Keep focus in a Text widget while a transient symbol menu is navigated.

	Parameters
	----------
	text : tkinter.Text
		Editor receiving backslash-to-Unicode completion.
	"""

	def __init__(self, text: tk.Text) -> None:
		"""Initialize the latex completion.

		Parameters
		----------
		text : tk.Text
			Text to inspect, display or transform.
		"""
		self.text = text
		self.popup = None
		self.matches = ()
		self.command = None
		self.tag = f"{type(self).__name__}:{text}"
		self.geometry_key = None
		text.bindtags((self.tag, *text.bindtags()))
		text.bind_class(self.tag, "<KeyPress>", self.keypress)
		text.bind("<KeyRelease>", self.keyrelease, add=True)
		text.bind("<Button-1>", lambda e: self.hide(), add=True)
		text.bind("<FocusOut>", lambda e: self.hide(), add=True)
		text.bind("<Unmap>", lambda e: self.hide(), add=True)
		text.bind("<Destroy>", self.destroy, add=True)

	def current_command(self) -> str | None:
		"""Return the current command for the latex completion.

		Returns
		-------
		str | None
			The current command for the latex completion.
		"""
		if self.text.tag_ranges("sel"):
			return None
		if hasattr(self.text,'source_offset'):
			cursor=self.text.source_offset('insert');source=self.text.app.document.text
			return self.prefix_before_cursor(source[source.rfind('\n',0,cursor)+1:cursor])
		return self.prefix_before_cursor(self.text.get("insert linestart", "insert"))

	def prefix_before_cursor(self, text: str) -> str | None:
		"""Extract the active LaTeX prefix from text before the cursor.

		Parameters
		----------
		text : str
			Current line before the insertion cursor.

		Returns
		-------
		str or None
			Unescaped LaTeX command prefix, when present.
		"""
		return command_before_cursor(text)

	def keyrelease(self, event: tk.Event) -> None:
		"""Update LaTeX completion after an editing key is released.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.keysym in ("Up", "Down", "Prior", "Next", "Return", "KP_Enter", "Tab", "Escape", "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R"):
			return
		self.update()

	def keypress(self, event: tk.Event) -> str | None:
		"""Return the keypress for the latex completion.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str | None
			The keypress for the latex completion.
		"""
		if not self.popup:
			return None
		manager=self.text._root().shortcuts
		action=manager.matching(event,'completion')
		if not action and manager.matching(event,'completion',defaults=True): self.hide(); return None
		if action=='completion_close': self.hide(); return 'break'
		if action=='completion_accept': self.accept(); return 'break'
		steps={'completion_up':-1,'completion_down':1,'completion_page_up':-8,'completion_page_down':8}
		if action in steps:
			selected=self.tree.selection(); row=int(selected[0]) if selected else 0
			row=max(0,min(len(self.matches)-1,row+steps[action]))
			self.tree.selection_set(str(row)); self.tree.see(str(row)); return 'break'
		if event.state & (4|8) or event.keysym in ('Left','Right','Home','End'): self.hide()

	def candidates(self,command: str) -> tuple[tuple[str, str], ...]:
		"""Return the candidates for the latex completion.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.

		Returns
		-------
		tuple[tuple[str, str], ...]
			The candidates for the latex completion.
		"""
		return matching_symbols(command)
	def headings(self) -> tuple[str, str]:
		"""Return the headings for the latex completion.

		Returns
		-------
		tuple[str, str]
			The headings for the latex completion.
		"""
		return ('Symbol','LaTeX command')
	def row_values(self,name: str,value: str) -> tuple[str, str]:
		"""Return the row values for the latex completion.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		tuple[str, str]
			The row values for the latex completion.
		"""
		return ('◌'+value if unicodedata.combining(value[0]) else value,name)
	def replacement(self,value: str) -> str:
		"""Return the replacement for the latex completion.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		str
			The replacement for the latex completion.
		"""
		return value

	def update(self) -> None:
		"""Update the latex completion."""
		command = self.current_command()
		matches = self.candidates(command) if command else ()
		box = self.text.bbox("insert")
		if not matches or not box:
			self.hide()
			return
		if not self.popup:
			self.popup = tk.Toplevel(self.text, takefocus=False)
			from tyx.ui.themes.surfaces import register_surface
			register_surface(self.popup)
			self.popup.withdraw()
			self.popup.overrideredirect(True)
			self.popup.transient(self.text.winfo_toplevel())
			frame = ttk.Frame(self.popup, borderwidth=1, relief="solid")
			frame.pack(fill="both", expand=True)
			self.tree = ttk.Treeview(frame, columns=("symbol", "name"), show="headings", selectmode="browse", takefocus=False)
			first,second=self.headings()
			self.tree.heading("symbol", text=first)
			self.tree.heading("name", text=second)
			self.tree.column("symbol", width=200 if isinstance(self,LabelCompletion) else 85, stretch=False, anchor="w" if isinstance(self,LabelCompletion) else "center")
			self.tree.column("name", width=250)
			self.tree.pack(side="left", fill="both", expand=True)
			scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
			scroll.pack(side="right", fill="y")
			self.tree.configure(yscrollcommand=scroll.set)
			self.tree.bind("<Button-1>", self.click)
		if self.matches != matches:
			self.tree.delete(*self.tree.get_children())
			for row, (name, value) in enumerate(matches):
				# Show combining marks against a dotted circle, inserting only the mark.
				self.tree.insert("", "end", iid=str(row), values=self.row_values(name,value))
			self.tree.selection_set("0")
			self.tree.see("0")
		self.matches, self.command = matches, command
		self.tree.configure(height=min(8, len(matches)))
		self.popup.update_idletasks()
		x, y, _, height = box
		x += self.text.winfo_rootx()
		y += self.text.winfo_rooty() + height
		width, popup_height = self.popup.winfo_reqwidth(), self.popup.winfo_reqheight()
		x = max(0, min(x, self.text.winfo_screenwidth() - width))
		if y + popup_height > self.text.winfo_screenheight():
			y -= popup_height + height
		geometry=f"+{x}+{max(0,y)}"
		if self.geometry_key!=geometry:self.popup.geometry(geometry);self.geometry_key=geometry
		if self.popup.state()=="withdrawn":self.popup.deiconify();self.popup.lift()

	def click(self, event: tk.Event) -> str:
		"""Return the click for the latex completion.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The click for the latex completion.
		"""
		row = self.tree.identify_row(event.y)
		if row:
			self.tree.selection_set(row)
			self.accept()
		return "break"

	def accept(self) -> None:
		"""Confirm the current latex completion selection."""
		if self.current_command() != self.command or not self.tree.selection():
			self.hide()
			return
		_, value = self.matches[int(self.tree.selection()[0])]
		# One undo step for the substitution, separate from the typed command.
		self.text.edit_separator()
		autoseparators = self.text.cget("autoseparators")
		self.text.configure(autoseparators=False)
		try:
			length=int(self.text.tk.call("string","length",self.command))
			self.text.replace(f"insert-{length}c", "insert", self.replacement(value))
		finally:
			self.text.configure(autoseparators=autoseparators)
		self.text.edit_separator()
		self.hide()
		self.text.focus_set()

	def hide(self) -> None:
		"""Hide the latex completion."""
		if self.popup:
			self.popup.destroy()
		self.popup = None
		self.geometry_key = None
		self.matches = ()
		self.command = None

	def destroy(self, event: tk.Event) -> None:
		"""Destroy the latex completion and release its resources.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget == self.text:
			self.hide()
			self.text.unbind_class(self.tag, "<KeyPress>")


class EmojiCompletion(LatexCompletion):
	"""Complete colon-prefixed Typst emoji with the symbol popup controls.

	Parameters
	----------
	text : tkinter.Text
		Editor receiving Typst emoji-to-Unicode completion.
	"""

	def prefix_before_cursor(self, text: str) -> str | None:
		"""Extract a Typst emoji prefix instead of a LaTeX command.

		Parameters
		----------
		text : str
			Current line before the insertion cursor.

		Returns
		-------
		str or None
			Colon-prefixed emoji name, when present.
		"""
		return emoji_before_cursor(text)

	def candidates(self, command: str) -> tuple[tuple[str, str], ...]:
		"""Filter Typst's emoji names by the current colon prefix.

		Parameters
		----------
		command : str
			Colon and the typed portion of a Typst emoji name.

		Returns
		-------
		tuple of tuple of str
			Matching Typst emoji names and Unicode strings.
		"""
		return tuple((name, value) for name, value in emoji_symbols().items() if name.startswith(command))

	def headings(self) -> tuple[str, str]:
		"""Label the shared popup with Typst emoji terminology.

		Returns
		-------
		tuple of str
			Emoji and Typst name column headings.
		"""
		return ('Emoji', 'Typst name')

	def accept(self) -> None:
		"""Insert an emoji as a separate source-model or Tk undo step."""
		if hasattr(self.text, 'source_offset'):self.text.app.document_break_group()
		super().accept()
		if hasattr(self.text, 'source_offset'):self.text.app.document_break_group()


class LabelCompletion(LatexCompletion):
	"""Complete existing @references and code label literals using live indexes.

	Parameters
	----------
	text : tkinter.Text
		Editor receiving label/reference completion.
	session : ComponentController
		Root, editable fragment or preview controller to update.
	code : bool, optional
		Treat the input as Typst code rather than markup. Defaults to
		``False``.
	"""
	def __init__(self,text: tk.Text,session: ComponentController,*,code: bool=False) -> None:
		"""Initialize the label completion.

		Parameters
		----------
		text : tk.Text
			Text to inspect, display or transform.
		session : ComponentController
			Shared document or editing session for this operation.
		code : bool, optional
			Source code to inspect, translate or render.
		"""
		self.session = session; self.code_mode = code; self.descriptions = {}
		super().__init__(text)

	def current_command(self) -> str | None:
		"""Return the current command for the label completion.

		Returns
		-------
		str | None
			The current command for the label completion.
		"""
		if self.text.tag_ranges('sel') or self.text.cget('state')=='disabled':return None
		line=self.text.get('insert linestart','insert')
		match=re.search(r'(@[\w.:-]*|<[^<>\s]*)$',line)
		if not match:return None
		if match.start() and (line[match.start()-1].isalnum() or line[match.start()-1] in '_\\@'):return None
		command=match[1]
		if hasattr(self.text,'source_offset'):
			if not self.text.projection_ready:return None
			document=self.session.document;source=document.text;cursor=self.text.source_offset('insert');index=document.index
		else:
			from tyx.core.syntax import Index
			source=self.text.get('1.0','end-1c');cursor=len(self.text.get('1.0','insert'));index=Index(source,code=self.code_mode)
		start=cursor-len(command)
		if command.startswith('@'):
			valid=any(span.start==start and span.kind=='reference' for span in index.references)
			if command=='@':valid=any(span.start<=start<span.end for span in index.prose_ranges)
			return command if valid else None
		# A partial <literal> is not yet indexed. Probe it with a closing bracket
		# to distinguish a code reference from a new markup label or opaque text.
		from tyx.core.syntax import Index
		probe=source if source[cursor:cursor+1]=='>' else source[:cursor]+'>'+source[cursor:]
		index=Index(probe,getattr(self.session,'inline_commands',()),code=self.code_mode)
		return command if any(span.start==start and span.kind=='label_reference' for span in index.references) else None

	def candidates(self,command: str) -> tuple[tuple[str, str], ...]:
		"""Return the candidates for the label completion.

		Parameters
		----------
		command : str
			Command name, callback or source command to process.

		Returns
		-------
		tuple[tuple[str, str], ...]
			The candidates for the label completion.
		"""
		from tyx.core.lexing import REF
		root=self.session.root_application;documents=[self.session.document]
		tab=getattr(self.session,'document_tab',None)
		if tab is not None:documents.append(tab.document)
		documents.extend(getattr(root,'project_documents',()))
		seen=set();names={};self.descriptions={}
		for document in documents:
			if id(document) in seen:continue
			seen.add(id(document));index=document.index
			targets={target.label.name:target for target in index.targets if target.label}
			for label in index.labels:
				name=label.name
				if name in names or not name.startswith(command[1:]):continue
				if command[0]=='@' and not REF.fullmatch('@'+name):continue
				names[name]=name;target=targets.get(name)
				file=document.path.name if getattr(document,'path',None) else 'Document'
				self.descriptions[name]=(f'{target.kind}: {target.description[:100]} — {file}' if target else file)
		return tuple((name,name) for name in sorted(names,key=lambda value:(value.casefold(),value)))[:250]

	def headings(self) -> tuple[str, str]:
		"""Return the headings for the label completion.

		Returns
		-------
		tuple[str, str]
			The headings for the label completion.
		"""
		return ('Label','Element / file')
	def row_values(self,name: str,value: str) -> tuple[str, str]:
		"""Return the row values for the label completion.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		tuple[str, str]
			The row values for the label completion.
		"""
		return name,self.descriptions.get(name,'')
	def replacement(self,value: str) -> str:
		"""Return the replacement for the label completion.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		str
			The replacement for the label completion.
		"""
		if self.command[0]=='@':return '@'+value
		return '<'+value+('' if self.text.get('insert','insert+1c')=='>' else '>')

	def accept(self) -> None:
		# WritingText has model-level undo, separate from Tk's raw Text undo.
		"""Confirm the current label completion selection."""
		if hasattr(self.text,'source_offset'):self.session.document_break_group()
		super().accept()
		if hasattr(self.text,'source_offset'):self.session.document_break_group()
