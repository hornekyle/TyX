"""Compact, reversible source edits instead of complete document snapshots."""
from __future__ import annotations
from typing import Iterable


from dataclasses import dataclass,field
import sys


@dataclass(frozen=True,slots=True)
class Change:
	"""One replacement, with offsets before and after its compound transaction.

	Parameters
	----------
	before : int
		Replacement start offset before the compound transaction.
	after : int
		Replacement start offset after the compound transaction.
	removed : str
		Exact source text removed by this replacement.
	inserted : str
		Exact replacement text inserted by this edit.
	"""
	before: int
	after: int
	removed: str
	inserted: str

	@property
	def nbytes(self) -> int:
		"""Return the retained source-byte estimate for this change.

		Returns
		-------
		int
			The retained source-byte estimate for this change.
		"""
		return sys.getsizeof(self)+sum(sys.getsizeof(value) for value in (self.before,self.after,self.removed,self.inserted))


@dataclass(frozen=True,slots=True)
class EditBatch:
	changes: tuple[Change, ...]

	@property
	def nbytes(self) -> int:
		"""Return the retained source-byte estimate for this edit batch.

		Returns
		-------
		int
			The retained source-byte estimate for this edit batch.
		"""
		return sys.getsizeof(self)+sys.getsizeof(self.changes)+sum(change.nbytes for change in self.changes)

	def apply(self,text: str,reverse: bool=False) -> str:
		"""Apply the batch edits to a source string in the requested direction.

		Parameters
		----------
		text : str
			Text to inspect, display or transform.
		reverse : bool, optional
			Whether to traverse or apply values in reverse order.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		edits=((c.after,c.after+len(c.inserted),c.removed) if reverse else (c.before,c.before+len(c.removed),c.inserted) for c in self.changes)
		return apply_edits(text,edits)


def record_edits(source: str, edits: Iterable[tuple[int, int, str]]) -> tuple[str, EditBatch]:
	"""Splice ordered edits while retaining equal-position ordering.

	Splice ordered, non-overlapping edits while preserving equal-position
	order.

	Document transactions sort once before recording. Reversal uses that
	recorded order too: adjacent deletions can share an after-offset and must
	restore their text in source order, rather than sorting by the replacement
	strings.

	Parameters
	----------
	source : str
		Unmodified Typst source to inspect or transform.
	edits : iterable of (int, int, str)
		Ordered non-overlapping replacements; equal-position edits retain
		their input order.

	Returns
	-------
	tuple of (str, EditBatch)
		Updated source and its reversible edit batch, empty for unchanged text.
	"""
	pieces: list[str] = []
	changes: list[Change] = []
	cursor=delta=0
	for start,end,value in edits:
		if not 0<=start<=end<=len(source) or start<cursor:raise ValueError('Invalid or overlapping source edits.')
		pieces.extend((source[cursor:start],value))
		removed=source[start:end]
		if removed!=value:changes.append(Change(start,start+delta,removed,value))
		delta+=len(value)-(end-start);cursor=end
	pieces.append(source[cursor:])
	return ''.join(pieces),EditBatch(tuple(changes))


def apply_edits(source: str, edits: Iterable[tuple[int, int, str]]) -> str:
	"""Splice ordered replacements without allocating undo records.

	Parameters
	----------
	source : str
		Original document source.
	edits : iterable of (int, int, str)
		Ordered non-overlapping source replacements.

	Returns
	-------
	str
		Updated source.
	"""
	pieces: list[str] = []
	cursor = 0
	for start, end, value in edits:
		if not 0 <= start <= end <= len(source) or start < cursor:
			raise ValueError('Invalid or overlapping source edits.')
		pieces.extend((source[cursor:start], value))
		cursor = end
	pieces.append(source[cursor:])
	return ''.join(pieces)


def merged_change(previous: Change,current: Change) -> Change | None:
	"""Coalesce nearby typing/deletion without growing an unlimited text buffer.

	Parameters
	----------
	previous : Change
		Earlier undo record to extend when the new edit is compatible.
	current : Change
		New edit to merge with the preceding undo record.

	Returns
	-------
	Change or None
		Combined undo record, or no record when the edits cannot be
		grouped.
	"""
	if sum(map(len,(previous.removed,previous.inserted,current.removed,current.inserted)))>4096:return None
	start=previous.before
	if not current.removed and current.before==start+len(previous.inserted):
		return Change(start,start,previous.removed,previous.inserted+current.inserted)
	if current.before==start and current.removed==previous.inserted:
		return Change(start,start,previous.removed,current.inserted)
	if not previous.inserted and not current.inserted:
		if current.before==start:return Change(start,start,previous.removed+current.removed,'')
		if current.before+len(current.removed)==start:
			return Change(current.before,current.before,current.removed+previous.removed,'')
	return None


@dataclass(slots=True)
class UndoStep:
	cursor: int
	renames: dict[str, str]
	batches: list[EditBatch]=field(default_factory=list)
	nbytes: int=256

	def __post_init__(self) -> None:
		"""Initialize the undo step accounting after dataclass construction."""
		self.nbytes+=self.metadata_bytes()

	def metadata_bytes(self) -> int:
		"""Estimate the memory retained by undo-step metadata.

		Returns
		-------
		int
			Estimated number of retained bytes.
		"""
		return sys.getsizeof(self.renames)+sum(sys.getsizeof(k)+sys.getsizeof(v) for k,v in self.renames.items())

	def append(self,batch: EditBatch) -> None:
		"""Append an edit batch and update the undo-step accounting.

		Parameters
		----------
		batch : EditBatch
			Batch used by this operation.
		"""
		if self.batches and len(self.batches[-1].changes)==len(batch.changes)==1:
			merged=merged_change(self.batches[-1].changes[0],batch.changes[0])
			if merged is not None:
				new=EditBatch((merged,));self.nbytes+=new.nbytes-self.batches[-1].nbytes
				self.batches[-1]=new;return
		self.batches.append(batch);self.nbytes+=batch.nbytes+8

	def apply(self,text: str,reverse: bool=False) -> str:
		"""Replay the undo step against the supplied source and metadata.

		Parameters
		----------
		text : str
			Text to inspect, display or transform.
		reverse : bool, optional
			Whether to traverse or apply values in reverse order.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		for batch in reversed(self.batches) if reverse else self.batches:text=batch.apply(text,reverse)
		return text
