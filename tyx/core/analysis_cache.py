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
		self.entries: OrderedDict[Hashable,tuple[object,int]]=OrderedDict()
		self.input_bytes=0

	def get(self, key: Hashable, create: Callable[[],Value], *, cost: int) -> Value:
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
		self.entries.clear();self.input_bytes=0
