"""Access device Enchant dictionaries in one background thread.

Device dictionary access through Enchant, isolated in one background
thread.
"""
from __future__ import annotations
from typing import Iterator, TYPE_CHECKING

if TYPE_CHECKING:
	from concurrent.futures import Future
	from tyx.core.syntax import Index
	import concurrent.futures
	import threading


from collections import OrderedDict
import ctypes as c
import ctypes.util
from concurrent.futures import ThreadPoolExecutor
import locale
from tyx.core.prose import WORD, URL, prose_words


class Enchant:
	def __init__(self) -> None:
		path=ctypes.util.find_library('enchant-2') or ctypes.util.find_library('enchant')
		if not path:
			try:
				from enchant import _enchant
				self.lib = _enchant.e
			except (ImportError,OSError):raise RuntimeError('No Enchant spell-checking library was detected.') from None
		else:self.lib=c.CDLL(path)
		self.callback = c.CFUNCTYPE(None,c.c_char_p,c.c_char_p,c.c_char_p,c.c_char_p,c.c_void_p)
		for name,args,result in (
			('enchant_broker_init',[],c.c_void_p),('enchant_broker_free',[c.c_void_p],None),
			('enchant_broker_list_dicts',[c.c_void_p,self.callback,c.c_void_p],None),
			('enchant_broker_request_dict',[c.c_void_p,c.c_char_p],c.c_void_p),
			('enchant_broker_free_dict',[c.c_void_p,c.c_void_p],None),
			('enchant_dict_check',[c.c_void_p,c.c_char_p,c.c_ssize_t],c.c_int),
			('enchant_dict_suggest',[c.c_void_p,c.c_char_p,c.c_ssize_t,c.POINTER(c.c_size_t)],c.POINTER(c.c_char_p)),
			('enchant_dict_free_string_list',[c.c_void_p,c.POINTER(c.c_char_p)],None),
			('enchant_dict_add',[c.c_void_p,c.c_char_p,c.c_ssize_t],None)):
			function=getattr(self.lib,name);function.argtypes=args;function.restype=result
		self.broker = self.lib.enchant_broker_init()
		if not self.broker:raise RuntimeError('Could not initialize Enchant.')
		self.dictionary = None; self.language = None

	def languages(self) -> list[str]:
		result=set()
		callback=self.callback(lambda tag,*rest:result.add(tag.decode('utf-8')))
		self.lib.enchant_broker_list_dicts(self.broker,callback,None)
		return sorted(result)

	def select(self,language: str) -> None:
		if self.language==language and self.dictionary:return
		if self.dictionary:self.lib.enchant_broker_free_dict(self.broker,self.dictionary)
		self.dictionary=self.lib.enchant_broker_request_dict(self.broker,language.encode('utf-8'))
		self.language=language
		if not self.dictionary:raise RuntimeError(f'Dictionary {language} is unavailable.')

	def check(self,word: str) -> list[str] | None:
		data=word.encode('utf-8')
		if self.lib.enchant_dict_check(self.dictionary,data,len(data))!=1:return None
		count=c.c_size_t()
		values=self.lib.enchant_dict_suggest(self.dictionary,data,len(data),c.byref(count))
		try:return [values[i].decode('utf-8') for i in range(min(count.value,5))] if values else []
		finally:
			if values:self.lib.enchant_dict_free_string_list(self.dictionary,values)

	def add(self,word: str) -> None:
		data=word.encode('utf-8');self.lib.enchant_dict_add(self.dictionary,data,len(data))

	def close(self) -> None:
		if self.dictionary:self.lib.enchant_broker_free_dict(self.broker,self.dictionary);self.dictionary=None
		if self.broker:self.lib.enchant_broker_free(self.broker);self.broker=None


def detect_languages() -> list[str]:
	try:engine=Enchant()
	except (OSError,RuntimeError,AttributeError):return []
	try:return engine.languages()
	finally:engine.close()


class SpellService:
	MAX_CACHE_WORDS = 8192

	def __init__(self) -> None:
		self.languages = detect_languages()
		self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix='spell-check')
		self.engine = None; self.cache: OrderedDict[tuple[str,str],list[str] | None] = OrderedDict(); self.ignored = set(); self.closed = False

	def default_language(self) -> str:
		preferred=locale.getlocale()[0] or 'en_US'
		return preferred if preferred in self.languages else next((tag for tag in self.languages if tag.startswith('en')),self.languages[0] if self.languages else '')

	def check(self,language: str,words: list[str],cancel: threading.Event|None=None) -> dict[str, list[str]]:
		if self.engine is None:self.engine=Enchant()
		self.engine.select(language)
		result={}
		for word in dict.fromkeys(words):
			if cancel is not None and cancel.is_set(): return {}
			if (language,word.casefold()) in self.ignored:continue
			key=language,word
			if key not in self.cache:self.cache[key]=self.engine.check(word)
			self.cache.move_to_end(key)
			if self.cache[key] is not None:result[word]=self.cache[key]
			while len(self.cache)>self.MAX_CACHE_WORDS:self.cache.popitem(last=False)
		return result

	def request(self,language: str,words: list[str]) -> concurrent.futures.Future:return self.pool.submit(self.check,language,words)

	def request_document(self, language: str, source: str, prose_ranges: tuple[int, int], hidden: tuple[int, int], cancel: threading.Event) -> concurrent.futures.Future:
		"""Extract and check words in the worker, using immutable scanner ranges.

		Parameters
		----------
		language : str
			Detected Enchant dictionary tag used for this spelling request.
		source : str
			Unmodified Typst source to inspect or transform.
		prose_ranges : tuple of (int, int)
			Immutable scanner-confirmed ranges eligible for word extraction.
		hidden : tuple of (int, int)
			Source intervals hidden by folded components.
		cancel : threading.Event
			Cancellation flag set when a newer spelling request supersedes this
			one.

		Returns
		-------
		concurrent.futures.Future
			Worker future yielding the spelling-check result.
		"""
		from types import SimpleNamespace
		from bisect import bisect_right
		def task() -> list[tuple[int, int, str, list[str]]]:
			intervals = sorted(hidden)
			words = []
			for a, b, word in prose_words(source, SimpleNamespace(prose_ranges=prose_ranges)):
				if cancel.is_set(): return []
				position = bisect_right(intervals, (a, len(source))) - 1
				if position >= 0 and a < intervals[position][1]: continue
				words.append((a, b, word))
			bad = self.check(language, [word for _, _, word in words], cancel) if words else {}
			return [(a, b, word, bad[word]) for a, b, word in words if word in bad] if not cancel.is_set() else []
		return self.pool.submit(task)

	def ignore(self,language: str,word: str) -> None:self.ignored.add((language,word.casefold()))

	def add(self,language: str,word: str) -> Future[None]:
		def task() -> None:
			if self.engine is None:self.engine=Enchant()
			self.engine.select(language);self.engine.add(word);self.cache.clear()
		return self.pool.submit(task)

	def close(self) -> None:
		if self.closed: return
		self.closed=True
		def cleanup() -> None:
			if self.engine:self.engine.close();self.engine=None
		self.pool.submit(cleanup).result()
		self.pool.shutdown(wait=True,cancel_futures=True)


__all__ = ['Enchant', 'SpellService', 'URL', 'WORD', 'detect_languages', 'prose_words']
