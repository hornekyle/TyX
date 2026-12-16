"""Overlap independent, Tk-free imports and settings discovery with UI setup."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import concurrent.futures
	import tyx.services.spelling


from tyx.settings.theme_types import PaletteSnapshot, ThemeSettings
from concurrent.futures import ThreadPoolExecutor


def load_spelling() -> tyx.services.spelling.SpellService:
	"""Discover spelling resources during background startup.

	Returns
	-------
	tyx.services.spelling.SpellService
		Value produced by the requested operation.
	"""
	from tyx.services.spelling import SpellService
	return SpellService()


def load_palette() -> PaletteSnapshot:
	"""Load desktop palette resources during background startup.

	Returns
	-------
	PaletteSnapshot
		Value produced by the requested operation.
	"""
	from tyx.platform.desktop_settings import palette_snapshot
	return palette_snapshot()


class StartupResources:
	"""Optional startup resources; workers never create or access Tk objects."""
	def __init__(self) -> None:
		"""Initialize the startup resources."""
		self.pool = ThreadPoolExecutor(max_workers=2,thread_name_prefix='startup')
		self._spelling = None
		self._palette = None
		self.spelling_claimed = False

	@property
	def spelling(self) -> concurrent.futures.Future:
		"""Submit dictionary discovery only when requested."""
		if self._spelling is None:self._spelling=self.pool.submit(load_spelling)
		return self._spelling

	@property
	def palette(self) -> concurrent.futures.Future:
		"""Submit palette discovery only when requested."""
		if self._palette is None:self._palette=self.pool.submit(load_palette)
		return self._palette

	def __enter__(self) -> StartupResources:
		"""Return this instance for context-managed resource use.

		Returns
		-------
		StartupResources
			This instance for context-managed resource use.
		"""
		return self

	def spell_service(self) -> tyx.services.spelling.SpellService:
		"""Return the spelling service prepared by the startup worker.

		Returns
		-------
		tyx.services.spelling.SpellService
			The spelling service prepared by the startup worker.
		"""
		service=self.spelling.result();self.spelling_claimed=True
		return service

	def __exit__(self,*error: None) -> None:
		"""Release resources when leaving the managed context.

		Parameters
		----------
		*error : tuple, optional
			Additional positional values supplied by the caller.
		"""
		if self._spelling is not None and not self.spelling_claimed:
			def dispose(future: concurrent.futures.Future) -> None:
				"""Release the exit resources after use.

				Parameters
				----------
				future : concurrent.futures.Future
					Background task whose completion or result is being inspected.
				"""
				if not future.cancelled() and future.exception() is None:future.result().close()
			self.spelling.add_done_callback(dispose)
		self.pool.shutdown(wait=False,cancel_futures=True)
