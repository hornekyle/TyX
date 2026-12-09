"""Overlap independent, Tk-free imports and settings discovery with UI setup."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import concurrent.futures
	import tyx.services.spelling


from tyx.settings.theme_types import PaletteSnapshot, ThemeSettings
from concurrent.futures import ThreadPoolExecutor


def load_spelling() -> tyx.services.spelling.SpellService:
	from tyx.services.spelling import SpellService
	return SpellService()


def load_palette() -> PaletteSnapshot:
	from tyx.platform.desktop_settings import palette_snapshot
	return palette_snapshot()


class StartupResources:
	"""Two bounded startup tasks; workers never create or access Tk objects."""
	def __init__(self) -> None:
		self.pool = ThreadPoolExecutor(max_workers=2,thread_name_prefix='startup')
		self.spelling = self.pool.submit(load_spelling)
		self.palette = self.pool.submit(load_palette)
		self.spelling_claimed = False

	def __enter__(self) -> StartupResources:return self

	def spell_service(self) -> tyx.services.spelling.SpellService:
		service=self.spelling.result();self.spelling_claimed=True
		return service

	def __exit__(self,*error: None) -> None:
		if not self.spelling_claimed:
			def dispose(future: concurrent.futures.Future) -> None:
				if not future.cancelled() and future.exception() is None:future.result().close()
			self.spelling.add_done_callback(dispose)
		self.pool.shutdown(wait=False,cancel_futures=True)
