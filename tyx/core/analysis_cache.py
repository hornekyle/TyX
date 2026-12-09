"""Bound derived snapshot analysis without owning editors or undo state."""
from __future__ import annotations
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import TypeVar, cast

Value=TypeVar('Value')


class AnalysisCache:
	MAX_ENTRIES=64
	MAX_INPUT_BYTES=2*1024*1024

	def __init__(self) -> None:
		"""Initialize the analysis cache."""
		self.entries: OrderedDict[Hashable,tuple[object,int]]=OrderedDict()
		self.input_bytes=0

	def get(self, key: Hashable, create: Callable[[],Value], *, cost: int) -> Value:
		"""Reuse analysis for identical text or compute and cache a new result.

		Parameters
		----------
		key : Hashable
			Key identifying the requested item or cached result.
		create : Callable[[], Value]
			Factory invoked only when no cached value exists for the key.
		cost : int
			Retained input bytes charged against the cache memory limit.

		Returns
		-------
		Value
			Previously cached analysis, or the value returned by the factory.
		"""
		if key in self.entries:
			self.entries.move_to_end(key)
			return cast(Value,self.entries[key][0])
		value=create()
		if cost<=self.MAX_INPUT_BYTES:
			self.entries[key]=(value,cost);self.input_bytes+=cost
			while len(self.entries)>self.MAX_ENTRIES or self.input_bytes>self.MAX_INPUT_BYTES:
				_,(_,size)=self.entries.popitem(last=False);self.input_bytes-=size
		return value

	def clear(self) -> None:
		"""Discard all cached fragment analyses and their retained source text."""
		self.entries.clear();self.input_bytes=0
