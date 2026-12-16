"""Own canonical source, undo transactions and byte-preserving I/O.

Canonical source, transactions, byte-preserving I/O, and reference
commands.
"""
from __future__ import annotations
from typing import Callable, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.commands import CustomCommand
	from tyx.core.figures import Figure
	from tyx.core.source_types import Span
	import pathlib
	import tyx.core.commands
	import tyx.core.figures
	import tyx.core.syntax


from dataclasses import dataclass
from pathlib import Path
import os
import tempfile
import time

from tyx.core.syntax import Index
from tyx.core.analysis_cache import AnalysisCache
from tyx.core.undo_history import UndoStep, record_edits


class ExternalFileChangedError(OSError):
	"""Saving would overwrite a changed or removed original file."""


@dataclass(frozen=True)
class DiskBaseline:
	"""An explicitly reviewed disk state, including an absent file.

	Parameters
	----------
	data : bytes or None
		Reviewed file bytes, or ``None`` when the file was missing.
	"""
	data: bytes | None


class Document:
	"""Own source and undo history independently of any Tk widgets.

	Parameters
	----------
	text : str, optional
		Initial canonical Typst source, with normalized line endings.
		Defaults to ``''``.
	path : str or pathlib.Path, optional
		Document file path, or no path for an unsaved document.
	inline_commands : iterable of str, optional
		Configured Typst command names recognized as foldable blocks.
	"""
	syntax='typst'
	MAX_HISTORY_STEPS=4096
	MAX_HISTORY_BYTES=64*1024*1024

	def __init__(self, text: str="", path: str | Path | None=None, inline_commands: Iterable[str]=()) -> None:
		"""Initialize the document.

		Parameters
		----------
		text : str, optional
			Text to inspect, display or transform.
		path : str | Path | None, optional
			Filesystem path of the file or directory being processed.
		inline_commands : Iterable[str], optional
			Inline commands used by this operation.
		"""
		self.read_only = False
		self.text = text
		self.inline_commands = tuple(inline_commands)
		self._index_commands: tuple[str, ...] | None = None
		self.path = Path(path).resolve() if path else None
		self.saved = text
		self.bom = False
		self.newline = "\n"
		self.original_bytes: bytes | None = None
		self._disk_stamp: tuple[Path, bytes, tuple[int, ...]] | None=None
		self.undo_stack: list[UndoStep] = []
		self.redo_stack: list[UndoStep] = []
		self._undo_bytes=self._redo_bytes=0
		self.revision = 0
		self._group: str | None = None
		self._time = 0.0
		self._index: Index | None = None
		self._index_text: str | None = None
		self._imports_revision = -1
		self.pending_renames: dict[str, str] = {}
		self.last_edit: tuple[str, str, tuple[tuple[int, int, str], ...]] | None = None
		self.plain_edit = False
		self.code_edit: Span | None = None
		self.code_context_edit = False

	@property
	def dirty(self) -> bool:
		"""Report whether the current source differs from the saved revision.

		Returns
		-------
		bool
			Whether the current source differs from the saved revision.
		"""
		return self.text != self.saved

	@property
	def index(self) -> Index:
		"""Return the syntax index for the current document revision.

		Returns
		-------
		Index
			The syntax index for the current document revision.
		"""
		if self._index_text is not self.text or self._index_commands != self.inline_commands:
			previous=self._index
			self._index = self.build_index()
			if previous is not None:
				old_context=tuple(previous.source[span.start:span.end] for span in previous.declarations)
				new_context=tuple(self.text[span.start:span.end] for span in self._index.declarations)
				self.code_context_edit|=old_context!=new_context
			self._index_commands = self.inline_commands
			self._index_text = self.text
		assert self._index is not None
		return self._index

	@property
	def analysis_cache(self) -> AnalysisCache:
		"""Return the analysis cache for the document.

		Returns
		-------
		AnalysisCache
			The analysis cache for the document.
		"""
		if getattr(self,'_analysis_source',None) is not self.text or getattr(self,'_analysis_commands',None)!=self.inline_commands:
			self._analysis_cache=AnalysisCache()
			self._analysis_source=self.text;self._analysis_commands=self.inline_commands
		return self._analysis_cache

	def shared_index(self, source: str, *, code: bool=False, commands: tuple[str,...] | None=None) -> Index:
		"""Reuse the syntax index shared by views of this document.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		code : bool, optional
			Source code to inspect, translate or render.
		commands : tuple[str, ...] | None, optional
			Commands used by this operation.

		Returns
		-------
		Index
			Value produced by the requested operation.
		"""
		commands=self.inline_commands if commands is None else commands
		if not code and commands==self.inline_commands and source==self.text:return self.index
		return self.analysis_cache.get(('syntax',source,commands,code),lambda:Index(source,commands,code=code),cost=len(source)*2)

	def build_index(self) -> Index:
		"""Build the index.

		Returns
		-------
		Index
			Value produced by the requested operation.
		"""
		return Index(self.text,self.inline_commands)

	@classmethod
	def load(cls, path: str | Path, inline_commands: Iterable[str]=()) -> Document:
		"""Load a document from disk while retaining its encoding and newlines.

		Parameters
		----------
		path : str | Path
			Filesystem path of the file or directory being processed.
		inline_commands : Iterable[str], optional
			Inline commands used by this operation.

		Returns
		-------
		Document
			Decoded document retaining its path, encoding and newline
			convention.
		"""
		from tyx.services.file_observer import stat_signature
		with Path(path).open('rb') as stream:
			before=stat_signature(os.fstat(stream.fileno()))
			data=stream.read()
			after=stat_signature(os.fstat(stream.fileno()))
		document=cls.from_bytes(data,path,inline_commands)
		if before==after:document._disk_stamp=(document.path,data,after)
		return document

	@property
	def baseline_signature(self) -> tuple[int, ...] | None:
		"""Return the signature of the exact bytes loaded from a stable file."""
		stamp=self._disk_stamp
		if stamp is not None and stamp[0]==self.path and stamp[1] is self.original_bytes:return stamp[2]
		self._disk_stamp=None
		return None

	@classmethod
	def from_bytes(cls, data: bytes, path: str | Path | None=None, inline_commands: Iterable[str]=()) -> Document:
		"""Decode document bytes while retaining their original storage format.

		Parameters
		----------
		data : bytes
			Input payload to inspect or transform.
		path : str | Path | None, optional
			Filesystem path of the file or directory being processed.
		inline_commands : Iterable[str], optional
			Inline commands used by this operation.

		Returns
		-------
		Document
			Decoded document retaining the original byte-storage metadata.
		"""
		text = data.decode("utf-8-sig")
		doc = cls(text.replace("\r\n", "\n"), path, inline_commands)
		doc.bom = data.startswith(b"\xef\xbb\xbf")
		doc.newline = "\r\n" if "\r\n" in text else "\n"
		doc.original_bytes = data
		return doc

	def save(self, path: str | Path | None=None, *, baseline: DiskBaseline | None = None) -> None:
		"""Atomically save UTF-8 source; unchanged files retain their exact bytes.

		Parameters
		----------
		path : str or pathlib.Path, optional
			Filesystem path used by this operation.
		baseline : DiskBaseline, optional
			Reviewed disk state; omitted to use the last loaded baseline.
		"""
		if self.read_only:raise ValueError('This document is read-only.')
		destination = Path(path).resolve() if path else self.path
		if destination is None:
			raise ValueError("Choose a destination first.")
		expected = self.original_bytes if baseline is None else baseline.data
		guard = baseline is not None or destination == self.path and self.original_bytes is not None
		def check_disk() -> None:
			"""Check the disk."""
			if not guard:return
			try:current=destination.read_bytes()
			except FileNotFoundError:current=None
			if current != expected:raise ExternalFileChangedError('This file changed on disk or was removed. Review the disk version before saving.')
		check_disk()
		data = self.original_bytes if not self.dirty and self.original_bytes is not None else (("\ufeff" if self.bom else "") + self.text.replace("\n", self.newline)).encode("utf-8")
		fd, name = tempfile.mkstemp(prefix=".tyx-", dir=destination.parent)
		try:
			with os.fdopen(fd, "wb") as stream:
				stream.write(data)
				stream.flush()
				os.fsync(stream.fileno())
			if destination.exists():
				os.chmod(name, destination.stat().st_mode)
			check_disk()
			os.replace(name, destination)
		finally:
			Path(name).unlink(missing_ok=True)
		self.path, self.saved, self.original_bytes = destination, self.text, data
		self._disk_stamp=None

	def use_disk_version(self, data: bytes, text: str | None=None) -> None:
		"""Adopt a reviewed disk baseline; replacing editor text remains undoable.

		Parameters
		----------
		data : bytes
			Reviewed on-disk document bytes, including any UTF-8 BOM.
		text : str, optional
			Text to inspect or transform, without changing the caller's buffer.
		"""
		disk=type(self).from_bytes(data,self.path,self.inline_commands)
		value=disk.text if text is None else text.replace('\r\n','\n')
		value.encode('utf-8')
		self.replace(0,len(self.text),value)
		self.saved=disk.text;self.original_bytes=data;self.bom=disk.bom;self.newline=disk.newline
		self._disk_stamp=None
		self._group=None

	def replace(self, start: int, end: int, value: str, cursor: int=0, group: str | None=None) -> None:
		"""Replace the document.

		Parameters
		----------
		start : int
			Inclusive start of the affected range.
		end : int
			Exclusive end of the affected range.
		value : str
			Value to validate, assign or convert.
		cursor : int, optional
			Parser position or token cursor used to read source.
		group : str | None, optional
			Group used by this operation.
		"""
		return self.replace_many([(start, end, value)], cursor, group)

	def replace_many(self, edits: Iterable[tuple[int, int, str]], cursor: int=0, group: str | None=None) -> None:
		"""Apply non-overlapping source edits as one undoable transaction.

		Parameters
		----------
		edits : iterable of (int, int, str)
			Non-overlapping source replacements as ``(start, end,
			replacement)``.
		cursor : int, optional
			Source offset used to restore the insertion cursor after the
			operation. Defaults to ``0``.
		group : str, optional
			Undo grouping key for consecutive compatible edit operations.
		"""
		if self.read_only:return
		edits = tuple(sorted(edits))
		text,batch=record_edits(self.text,edits)
		if text == self.text:
			return
		now = time.monotonic()
		if group is None or group != self._group or now - self._time > 0.7 or not self.undo_stack or self.undo_stack[-1].nbytes+batch.nbytes>self.MAX_HISTORY_BYTES:
			step=UndoStep(cursor,self.pending_renames.copy())
			self.undo_stack.append(step);self._undo_bytes+=step.nbytes
		step=self.undo_stack[-1];previous=step.nbytes;step.append(batch)
		self._undo_bytes+=step.nbytes-previous
		while len(self.undo_stack)>1 and (len(self.undo_stack)>self.MAX_HISTORY_STEPS or self._undo_bytes>self.MAX_HISTORY_BYTES):
			self._undo_bytes-=self.undo_stack.pop(0).nbytes
		self._time, self._group = now, group
		before = self.text
		self.plain_edit = False
		self.code_edit=None
		self.code_context_edit=False
		if self.syntax=='typst' and len(edits) == 1 and self._index_text is before and self._index_commands == self.inline_commands:
			from tyx.core.incremental import prose_index
			assert self._index is not None
			index = prose_index(self._index, text, *edits[0])
			if index is None:
				from tyx.core.code_editing import code_index
				update=code_index(self._index,text,*edits[0])
				if update is not None:
					index=update.index
					self.code_edit=update.region
					self.code_context_edit=update.declarations_changed
			if index is not None:
				self._index = index
				self._index_text = text
				self.plain_edit = True
		self.last_edit = before, text, edits
		self.text = text
		if hasattr(self,'_analysis_cache'):self._analysis_cache.clear();self._analysis_source=text
		self.revision += 1
		self.redo_stack.clear()
		self._redo_bytes=0

	@property
	def history_bytes(self) -> int:
		"""Return the memory accounted for by retained undo history.

		Returns
		-------
		int
			The memory accounted for by retained undo history.
		"""
		return self._undo_bytes+self._redo_bytes

	def undo(self, cursor: int) -> int:
		"""Undo the document.

		Parameters
		----------
		cursor : int
			Parser position or token cursor used to read source.

		Returns
		-------
		int
			Source position restored by undo, or None when no undo is
			available.
		"""
		return self._restore(self.undo_stack, self.redo_stack, cursor,True)

	def redo(self, cursor: int) -> int:
		"""Redo the document.

		Parameters
		----------
		cursor : int
			Parser position or token cursor used to read source.

		Returns
		-------
		int
			Source position restored by redo, or None when no redo is
			available.
		"""
		return self._restore(self.redo_stack, self.undo_stack, cursor,False)

	def _restore(self, source: list[UndoStep], destination: list[UndoStep], cursor: int,reverse: bool) -> int:
		"""Restore source and metadata from an undo-history snapshot.

		Parameters
		----------
		source : list[UndoStep]
			Source text or source resource consumed by the operation.
		destination : list[UndoStep]
			Destination used by this operation.
		cursor : int
			Parser position or token cursor used to read source.
		reverse : bool
			Whether to traverse or apply values in reverse order.

		Returns
		-------
		int
			Integer result of the requested calculation or lookup.
		"""
		if not source:
			return cursor
		step=source[-1]
		text=step.apply(self.text,reverse)
		source.pop();destination.append(step)
		if reverse:self._undo_bytes-=step.nbytes;self._redo_bytes+=step.nbytes
		else:self._redo_bytes-=step.nbytes;self._undo_bytes+=step.nbytes
		position,renames=step.cursor,step.renames
		previous_metadata=step.metadata_bytes()
		step.cursor,step.renames=cursor,self.pending_renames.copy()
		metadata_delta=step.metadata_bytes()-previous_metadata
		step.nbytes+=metadata_delta
		if reverse:self._redo_bytes+=metadata_delta
		else:self._undo_bytes+=metadata_delta
		self.last_edit = None
		self.plain_edit = False
		self.code_edit=None
		self.code_context_edit=False
		self.text = text
		if hasattr(self,'_analysis_cache'):self._analysis_cache.clear();self._analysis_source=text
		self.pending_renames = renames.copy()
		self._group = None
		self.revision += 1
		return position

	def rename_label(self, old: str, new: str, cursor: int=0) -> None:
		"""Rename a unique literal label and its literal references atomically.

		Parameters
		----------
		old : str
			Existing unique literal label name.
		new : str
			Validated replacement label name.
		cursor : int, optional
			Source offset used to restore the insertion cursor after the
			operation. Defaults to ``0``.
		"""
		from tyx.core.lexing import valid_label_name
		if not valid_label_name(new):
			raise ValueError("Use letters, numbers, underscores, hyphens, dots, or colons; start with a letter, number, or underscore.")
		index = self.index
		if sum(span.name == old for span in index.labels) != 1:
			raise ValueError("Rename requires exactly one definition of the old label.")
		if new != old and any(span.name == new for span in index.labels):
			raise ValueError("That label already exists.")
		edits = [(s.start, s.end, f"<{new}>" if s.kind in ("label", "label_reference") else f"@{new}") for s in index.labels + index.references if s.name == old]
		self.replace_many(edits, cursor)

	def context_before(self, offset: int) -> str:
		"""Return the context before for the document.

		Parameters
		----------
		offset : int
			Python character offset in the source text.

		Returns
		-------
		str
			The context before for the document.
		"""
		from bisect import bisect_right
		index=self.index
		fragment_cost=len(self.text)*2 if isinstance(self,SourceFragment) else 0
		def declarations() -> tuple[tuple[int,...],int]:
			"""Return the declarations for the context before.

			Returns
			-------
			tuple[tuple[int, ...], int]
				The declarations for the context before.
			"""
			return tuple(sorted(span.end for span in index.declarations)),sum(span.end-span.start for span in index.declarations)*2
		ends,cost=self.analysis_cache.get(('context-ends',self.text,self.inline_commands),declarations,cost=len(index.declarations)*8+fragment_cost)
		count=bisect_right(ends,offset)
		return self.analysis_cache.get(('context',self.text,self.inline_commands,count),lambda:index.context_before(offset),cost=cost+fragment_cost)

	def imports_before(self, offset: int) -> str:
		"""Keep every preceding import, in source order, for body previews.

		Parameters
		----------
		offset : int
			Python character offset in the original source.

		Returns
		-------
		str
			Preceding import declarations in their original source order.
		"""
		from bisect import bisect_right
		from weakref import ref
		index = self.index
		cached = getattr(self, '_imports_index', None)
		if cached is None or cached() is not index or self._imports_revision != self.revision:
			imports = [span for span in index.declarations if span.kind == 'import']
			self._import_ends = [span.end for span in imports]
			self._import_texts = [self.text[span.start:span.end] for span in imports]
			self._imports_index = ref(index)
			self._imports_revision = self.revision
			self._imports_prefix = (-1, '')
		count = bisect_right(self._import_ends, offset)
		if self._imports_prefix[0] != count:
			self._imports_prefix = count, '\n'.join(self._import_texts[:count])
		return self._imports_prefix[1]

	def fragment(self, span: tyx.core.syntax.Span, transparent_indent: bool=False) -> Document:
		"""Return the fragment for the document.

		Parameters
		----------
		span : tyx.core.syntax.Span
			Half-open source range identifying the affected construct.
		transparent_indent : bool, optional
			Whether to enable transparent indent for this operation.

		Returns
		-------
		Document
			The fragment for the document.
		"""
		return SourceFragment(self, span, transparent_indent)

	def edit_figure(self, figure: Figure, caption: str, body: str, name: str, renames: dict[str, str] | None=None, *, arguments: str | None=None) -> None:
		"""Commit figure fields and their reference renames as one source transaction.

		With unchanged other arguments, only content and label ranges are patched.
		Editing other arguments rebuilds their list while retaining the caption
		position. Both paths commit atomically with literal reference updates.

		Parameters
		----------
		figure : Figure
			Indexed figure whose original argument and field ranges are
			retained.
		caption : str
			Staged caption source, without its outer content brackets.
		body : str
			Staged body source, without its outer content brackets.
		name : str
			Literal label or command name, without its Typst delimiters.
		renames : dict of str to str, optional
			Pending old-to-new label mappings to commit with the content.
		arguments : str, optional
			Typst argument source, without surrounding parentheses.
		"""
		from tyx.core.figures import figure_at, figure_arguments
		self._validate_content(caption)
		self._validate_content(body)
		if arguments is None or arguments==figure.arguments_value:
			self._edit_fields(figure, figure.caption, caption, body, name, renames, figure_at, True)
		else:
			value = figure_arguments(self.text,figure,caption,arguments)
			self._edit_fields(figure, figure.arguments, value, body, name, renames, figure_at, False)

	def edit_command(self, command: CustomCommand, arguments: str, body: str, name: str, renames: dict[str, str] | None=None) -> None:
		"""Commit raw arguments and body; omit parentheses for a blank field.

		Parameters
		----------
		command : CustomCommand
			Indexed configured command whose staged fields are committed.
		arguments : str
			Typst argument source, without surrounding parentheses.
		body : str
			Staged body source, without its outer content brackets.
		name : str
			Literal label or command name, without its Typst delimiters.
		renames : dict of str to str, optional
			Pending old-to-new label mappings to commit with the content.
		"""
		from tyx.core.commands import command_at, validate_arguments
		self._validate_content(body)
		if arguments.strip():
			validate_arguments(arguments)
			first = command.arguments
			value = arguments if command.argument_group else "("+arguments+")"
		else:
			first = command.argument_group or command.arguments
			value = ""
		self._edit_fields(command, first, value, body, name, renames,
			lambda text, start: command_at(text, start, self.inline_commands), False)

	@staticmethod
	def _validate_content(value: str) -> None:
		"""Check that content edits retain balanced enclosing delimiters.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.
		"""
		from tyx.core.lexing import group_end
		if group_end("[" + value + "]", 0) != len(value) + 2:
			raise ValueError("Close all content brackets, equations, and code groups before applying the component.")

	def _edit_fields(self, block: tyx.core.commands.CustomCommand|tyx.core.figures.Figure, first: tyx.core.syntax.Span, value: str, body: str, name: str, renames: dict[str, str] | None, recognize: Callable[[str, int], tyx.core.commands.CustomCommand|tyx.core.figures.Figure|None], content_first: bool) -> None:
		"""Apply related component-field changes as one source edit.

		Parameters
		----------
		block : tyx.core.commands.CustomCommand | tyx.core.figures.Figure
			Indexed figure or command whose content is being processed.
		first : tyx.core.syntax.Span
			First value or interval in the operation.
		value : str
			Value to validate, assign or convert.
		body : str
			Body content or syntax node being processed.
		name : str
			Name of the requested item, field or resource.
		renames : dict[str, str] | None
			Mapping from previous label names to their replacement names.
		recognize : Callable[[str, int], tyx.core.commands.CustomCommand | tyx.core.figures.Figure | None]
			Parser used to recognize the figure or command after editing.
		content_first : bool
			Whether the first edited field contains markup rather than code.
		"""
		from collections import Counter
		from tyx.core.lexing import valid_label_name
		if name and not valid_label_name(name):
			raise ValueError("Use a label without spaces or angle brackets.")
		mapping = merge_renames({}, renames or {})
		old = block.label.name if block.label else ""
		if old and name and old != name:
			mapping = merge_renames(mapping, {old: name})
		if any(sum(label.name == name for label in self.index.labels) > 1 for name in mapping):
			raise ValueError("Cannot rename a duplicated label; resolve the duplicate definitions first.")
		value = rewrite_references(value, mapping, self.inline_commands, code=not content_first)
		body = rewrite_references(body, mapping, self.inline_commands)
		edits = [(first.start, first.end, value), (block.body.start, block.body.end, body)]
		if block.label:
			edits.append((block.label.start, block.label.end, f"<{name}>" if name else ""))
		elif name:
			edits.append((block.body.end + 1, block.body.end + 1, f" <{name}>"))
		for ref in self.index.references:
			if ref.name in mapping and not any(a <= ref.start < b for a, b, _ in edits):
				value = f"@{mapping[ref.name]}" if ref.kind == "reference" else f"<{mapping[ref.name]}>"
				edits.append((ref.start, ref.end, value))
		candidate = self.text
		for start, end, value in sorted(edits, reverse=True):
			candidate = candidate[:start] + value + candidate[end:]
		before = Counter(label.name for label in self.index.labels)
		after = Counter(label.name for label in Index(candidate, self.inline_commands).labels)
		if any(count > 1 and count > before[label] for label, count in after.items()):
			raise ValueError("That edit would create duplicate labels. Choose a unique label.")
		# Recognition must survive the edit; block bodies are never compiled here.
		shift = sum(len(value) - (end - start) for start, end, value in edits if end <= block.span.start)
		if recognize(candidate, block.span.start + shift) is None:
			raise ValueError("The edited component no longer has the expected structure.")
		self.replace_many(edits, block.span.start)
		self.pending_renames = merge_renames(self.pending_renames, mapping)


def merge_renames(existing: dict[str, str], incoming: dict[str, str]) -> dict[str, str]:
	"""Compose staged label changes, including repeated renames of one label.

	Parameters
	----------
	existing : dict of str to str
		Earlier staged old-to-new label mappings.
	incoming : dict of str to str
		New label mappings to compose with the earlier mappings.

	Returns
	-------
	dict of str to str
		Composed mappings with identity renames removed.
	"""
	result = existing.copy()
	for old, new in incoming.items():
		result = {key: new if value == old else value for key, value in result.items()}
		result[old] = new
	return {key: value for key, value in result.items() if key != value}


def rewrite_references(text: str, mapping: dict[str, str], inline_commands: tuple[str, ...]=(), *, code: bool=False) -> str:
	"""Rewrite references to renamed labels without altering other source.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.
	mapping : dict[str, str]
		Mapping used to translate keys, names or source positions.
	inline_commands : tuple[str, ...], optional
		Inline commands used by this operation.
	code : bool, optional
		Source code to inspect, translate or render.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	for ref in sorted(Index(text, inline_commands, code=code).references, key=lambda item: item.start, reverse=True):
		if ref.name in mapping:
			value = f"@{mapping[ref.name]}" if ref.kind == "reference" else f"<{mapping[ref.name]}>"
			text = text[:ref.start] + value + text[ref.end:]
	return text


class SourceFragment(Document):
	"""An editable child snapshot tied to a range of an immutable parent draft.

	Nested editors get independent undo and folding state. Only applying their
	containing component writes back to the parent, ultimately to the root
	document. No extra on-disk representation is introduced.

	Parameters
	----------
	parent : Document
		Parent document snapshot from which this fragment is derived.
	span : Span
		Half-open source range of the component or field.
	transparent_indent : bool, optional
		Hide the outer content margin and restore it when serializing
		edits. Defaults to ``False``.
	"""

	def __init__(self, parent: Document, span: Span, transparent_indent: bool=False) -> None:
		"""Initialize the source fragment.

		Parameters
		----------
		parent : Document
			Parent widget or controller that owns the created resource.
		span : Span
			Half-open source range identifying the affected construct.
		transparent_indent : bool, optional
			Whether to enable transparent indent for this operation.
		"""
		from tyx.core.content_layout import ContentLayout
		def snapshot() -> tuple[str,ContentLayout | None]:
			"""Snapshot the init.

			Returns
			-------
			tuple[str, ContentLayout | None]
				Collected values in the order and structure defined by this
				operation.
			"""
			raw=parent.text[span.start:span.end]
			return raw,ContentLayout(raw) if transparent_indent else None
		raw,self.layout=parent.analysis_cache.get(('fragment',parent.text,span.start,span.end,transparent_indent),snapshot,cost=(span.end-span.start+(len(parent.text) if isinstance(parent,SourceFragment) else 0))*2)
		super().__init__(self.layout.text if self.layout else raw, parent.path, parent.inline_commands)
		self.parent, self.origin = parent, span

	@property
	def analysis_cache(self) -> AnalysisCache:
		"""Return the analysis cache for the source fragment.

		Returns
		-------
		AnalysisCache
			The analysis cache for the source fragment.
		"""
		return self.parent.analysis_cache

	def build_index(self) -> Index:
		"""Build the index.

		Returns
		-------
		Index
			Value produced by the requested operation.
		"""
		return self.parent.shared_index(self.text,commands=self.inline_commands)

	@property
	def serialized_text(self) -> str:
		"""Return fragment source with its original presentation margin restored.

		Returns
		-------
		str
			Fragment source with its original presentation margin restored.
		"""
		return self.layout.serialize(self.text) if self.layout else self.text

	def context_before(self, offset: int) -> str:
		"""Return the context before for the source fragment.

		Parameters
		----------
		offset : int
			Python character offset in the source text.

		Returns
		-------
		str
			The context before for the source fragment.
		"""
		return self.parent.context_before(self.origin.start) + "\n" + super().context_before(offset)

	def imports_before(self, offset: int) -> str:
		"""Return the imports before for the source fragment.

		Parameters
		----------
		offset : int
			Python character offset in the source text.

		Returns
		-------
		str
			The imports before for the source fragment.
		"""
		parent, local = self.parent.imports_before(self.origin.start), super().imports_before(offset)
		if not local:return parent
		if not parent:return local
		previous = getattr(self, '_combined_imports', None)
		if previous is None or previous[:2] != (parent, local):
			self._combined_imports = parent, local, parent+'\n'+local
		return self._combined_imports[2]

	def save(self, path: str | Path | None=None, *, baseline: DiskBaseline | None = None) -> None:
		"""Apply the edited fragment to its parent source document.

		Parameters
		----------
		path : str | Path | None, optional
			Destination path for the generated or saved file.
		baseline : DiskBaseline | None, optional
			Baseline used by this operation.
		"""
		raise ValueError("Apply this fragment to its containing document before saving.")
