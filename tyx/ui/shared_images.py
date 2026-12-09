"""Interpreter-local decoded images shared by document and viewer owners."""
from __future__ import annotations
from collections import OrderedDict
from collections.abc import Callable, Hashable
from dataclasses import dataclass
import tkinter as tk
from weakref import ref, ReferenceType, WeakKeyDictionary, WeakValueDictionary
from PIL import Image, ImageTk


@dataclass
class SharedPhoto:
	photo: ImageTk.PhotoImage
	origin: tuple[int,int]=(0,0)


class SharedImages:
	MAX_BYTES=64*1024*1024
	MAX_IMAGES=256

	def __init__(self, root: tk.Misc) -> None:
		"""Initialize the shared images.

		Parameters
		----------
		root : tk.Misc
			Root directory or owning application for this operation.
		"""
		self.root=root
		self.entries: OrderedDict[tuple[ReferenceType[object],Hashable],tuple[SharedPhoto,int]]=OrderedDict()
		self.live: WeakValueDictionary[tuple[ReferenceType[object],Hashable],ImageTk.PhotoImage]=WeakValueDictionary()
		self.generations: WeakKeyDictionary[object,int]=WeakKeyDictionary()
		self.expired: list[ReferenceType[object]]=[]
		self.nbytes=0

	def prune(self) -> None:
		"""Prune the shared images."""
		if not self.expired:return
		expired=set(self.expired);self.expired.clear()
		for key in tuple(self.entries):
			if key[0] in expired:self.nbytes-=self.entries.pop(key)[1]
		for key in tuple(self.live):
			if key[0] in expired:self.live.pop(key,None)

	def advance(self, owner: object, generation: int) -> None:
		"""Advance the shared images.

		Parameters
		----------
		owner : object
			Object whose resource use is registered or being updated.
		generation : int
			Generation used by this operation.
		"""
		if self.generations.get(owner)==generation:return
		self.generations[owner]=generation
		for key in tuple(self.entries):
			if key[0]() is owner:self.nbytes-=self.entries.pop(key)[1]
		for key in tuple(self.live):
			if key[0]() is owner:self.live.pop(key,None)

	def get(self, owner: object, key: Hashable) -> SharedPhoto | None:
		"""Get the shared images.

		Parameters
		----------
		owner : object
			Object whose resource use is registered or being updated.
		key : Hashable
			Key identifying the requested item or cached result.

		Returns
		-------
		SharedPhoto | None
			Result of the operation, or None when no value is available.
		"""
		self.prune();identity=(ref(owner),key)
		entry=self.entries.get(identity)
		if entry is not None:self.entries.move_to_end(identity);return entry[0]
		photo=self.live.get(identity)
		return SharedPhoto(photo,getattr(photo,'shared_origin',(0,0))) if photo is not None else None

	def image(self, owner: object, key: Hashable, load: Callable[[],Image.Image], *, origin: tuple[int,int]=(0,0)) -> SharedPhoto:
		"""Return the image for the shared images.

		Parameters
		----------
		owner : object
			Object whose resource use is registered or being updated.
		key : Hashable
			Key identifying the requested item or cached result.
		load : Callable[[], Image.Image]
			Load used by this operation.
		origin : tuple[int, int], optional
			Origin used by this operation.

		Returns
		-------
		SharedPhoto
			The image for the shared images.
		"""
		cached=self.get(owner,key)
		if cached is not None:return cached
		with load() as image:
			size=image.width*image.height*4
			result=SharedPhoto(ImageTk.PhotoImage(image,master=self.root),origin)
		result.photo.shared_origin=origin
		identity=(ref(owner,self.expired.append),key)
		self.live[identity]=result.photo
		if size<=self.MAX_BYTES:
			self.entries[identity]=(result,size);self.nbytes+=size
			while len(self.entries)>self.MAX_IMAGES or self.nbytes>self.MAX_BYTES:
				_,(_,removed)=self.entries.popitem(last=False);self.nbytes-=removed
		return result

	def clear(self) -> None:
		"""Clear the shared images."""
		self.entries.clear();self.live.clear();self.generations.clear();self.expired.clear();self.nbytes=0
