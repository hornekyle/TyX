"""MuPDF access confined to one spawned process, with bounded visible tiles."""
from __future__ import annotations
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor, Future
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from pathlib import Path
import math
import multiprocessing
import time
from typing import Any

Stamp = tuple[int,int,int,int]
Tile = tuple[int,float,int,int]
TILE_SIZE = 512


@dataclass(frozen=True)
class PdfBookmark:
	level: int
	title: str
	page: int | None
	position: tuple[float,float] | None=None


@dataclass(frozen=True)
class PdfLink:
	rect: tuple[float,float,float,float]
	page: int
	position: tuple[float,float] | None=None


@dataclass(frozen=True)
class PdfInfo:
	stamp: Stamp
	sizes: tuple[tuple[float,float],...]
	bookmarks: tuple[PdfBookmark,...]=()
	links: tuple[tuple[PdfLink,...],...]=()


_worker_document: Any = None
_worker_path = ''
_worker_info: PdfInfo | None = None


def file_stamp(path: str | Path) -> Stamp:
	"""Return the PDF file metadata used to detect external updates.

	Parameters
	----------
	path : str | Path
		Filesystem path of the file or directory being processed.

	Returns
	-------
	Stamp
		Modification time, byte size, change time and inode of the PDF
		file.
	"""
	stat=Path(path).stat()
	return stat.st_mtime_ns,stat.st_size,stat.st_ctime_ns,stat.st_ino


def scan_pdf(path: str, force: bool=False) -> PdfInfo | None:
	"""Reload a stable byte snapshot without holding the source file open.

	Parameters
	----------
	path : str
		PDF filename.
	force : bool, optional
		Reopen even if the file signature is unchanged. Defaults to False.

	Returns
	-------
	PdfInfo or None
		New page metadata, or None when the loaded snapshot is unchanged.
	"""
	import pymupdf
	global _worker_document,_worker_path,_worker_info
	before=file_stamp(path)
	if not force and path==_worker_path and _worker_info is not None and before==_worker_info.stamp:return None
	data=Path(path).read_bytes()
	if file_stamp(path)!=before:raise ValueError('PDF is being updated; retrying.')
	document=pymupdf.open(stream=data,filetype='pdf')
	try:
		if document.needs_pass:raise ValueError('Password-protected PDFs are not supported yet.')
		if not document.page_count:raise ValueError('The PDF has no pages.')
		bookmarks=[]
		for level,title,page,destination in document.get_toc(simple=False):
			target=page-1 if destination.get('kind')==pymupdf.LINK_GOTO and 1<=page<=document.page_count else None
			point=destination.get('to');position=None
			if target is not None and point is not None and math.isfinite(point.x) and math.isfinite(point.y):position=(float(point.x),float(point.y))
			bookmarks.append(PdfBookmark(max(1,int(level)),str(title),target,position))
		sizes=[];links=[]
		for page in document:
			sizes.append((float(page.rect.width),float(page.rect.height)));page_links=[]
			for item in page.get_links():
				target=item.get('page',-1);rect=item.get('from');point=item.get('to');kind=item.get('kind')
				if kind==pymupdf.LINK_NAMED:
					target={'NextPage':page.number+1,'PrevPage':page.number-1,'FirstPage':0,'LastPage':document.page_count-1}.get(item.get('nameddest'),-1)
				elif kind!=pymupdf.LINK_GOTO:continue
				if not isinstance(target,int) or not 0<=target<document.page_count or rect is None:continue
				if rect.is_empty or rect.is_infinite or not all(math.isfinite(value) for value in rect):continue
				position=(float(point.x),float(point.y)) if point is not None and math.isfinite(point.x) and math.isfinite(point.y) else None
				# MuPDF supplies both hit rectangles and targets in displayed page coordinates.
				page_links.append(PdfLink((float(rect.x0),float(rect.y0),float(rect.x1),float(rect.y1)),target,position))
			links.append(tuple(page_links))
		info=PdfInfo(before,tuple(sizes),tuple(bookmarks),tuple(links))
		if any(not math.isfinite(value) or value<=0 for size in info.sizes for value in size):raise ValueError('PDF page dimensions are invalid.')
	except Exception:
		document.close();raise
	if _worker_document is not None:_worker_document.close()
	_worker_document=document;_worker_path=path;_worker_info=info
	return info


def render_tile(tile: Tile) -> tuple[bytes,int,int]:
	"""Rasterize the requested visible PDF tile through MuPDF.

	Parameters
	----------
	tile : Tile
		Page, scale and pixel coordinates identifying a rendered tile.

	Returns
	-------
	tuple[bytes, int, int]
		Encoded PNG bytes and the horizontal and vertical pixel origin.
	"""
	import pymupdf
	page,scale,x,y=tile
	if _worker_document is None:raise ValueError('PDF is not loaded.')
	item=_worker_document[page];rect=item.rect
	clip=pymupdf.Rect(x/scale,y/scale,min((x+TILE_SIZE)/scale,rect.width),min((y+TILE_SIZE)/scale,rect.height))
	pix=item.get_pixmap(matrix=pymupdf.Matrix(scale,scale),clip=clip,alpha=False)
	return pix.tobytes('png'),pix.x,pix.y


class PdfService:
	"""Serialize loading, watching and tile rendering outside the GUI process.

	Parameters
	----------
	path : pathlib.Path
		Read-only source PDF.
	"""
	scan=staticmethod(scan_pdf)
	render=staticmethod(render_tile)
	MAX_CACHE_BYTES=32*1024*1024
	MAX_CACHE_TILES=128

	def __init__(self, path: Path) -> None:
		"""Initialize the PDF service.

		Parameters
		----------
		path : Path
			Filesystem path of the file or directory being processed.
		"""
		self.path=path
		self.pool=ProcessPoolExecutor(max_workers=1,mp_context=multiprocessing.get_context('spawn'))
		self.info: PdfInfo | None=None;self.version=0;self.error='';self.closed=False
		self.cache: OrderedDict[Tile,tuple[bytes,int,int]]=OrderedDict();self.cache_bytes=0
		self.requests: dict[object,tuple[Tile,...]]={}
		self.failed: dict[Tile,str]={}
		self.future: Future[Any] | None=None;self.job: tuple[str,Tile | None,int] | None=None
		self.scan_pending=True;self.force=False;self.listeners=set()

	def reload(self) -> None:
		"""Schedule a fresh scan of the PDF regardless of its cached stamp."""
		self.force=True;self.scan_pending=True;self.wake()

	def wake(self) -> None:
		"""Notify views that requested work is available."""
		for callback in tuple(self.listeners):callback()

	def request(self, owner: object, tiles: tuple[Tile,...]) -> None:
		"""Register the PDF tiles needed by one view.

		Parameters
		----------
		owner : object
			Object whose resource use is registered or being updated.
		tiles : tuple[Tile, ...]
			Tiles used by this operation.
		"""
		self.requests[owner]=tiles
		wanted={tile for values in self.requests.values() for tile in values}
		for tile in self.failed.keys()-wanted:del self.failed[tile]
		for tile in tiles:
			if tile in self.cache:self.cache.move_to_end(tile)
		if self.scan_pending or self.future is not None or any(tile not in self.cache and tile not in self.failed for tile in tiles):self.wake()

	def poll(self) -> None:
		"""Collect PDF worker results and schedule visible rendering work."""
		if self.closed:return
		if self.future is not None:
			if not self.future.done():return
			job=self.job
			try:
				result=self.future.result()
				if job[0]=='scan':
					self.error=''
					if result is not None:
						self.info=result;self.version+=1;self.cache.clear();self.cache_bytes=0;self.failed.clear();self.requests.clear()
				elif job[2]==self.version:
					self.cache[job[1]]=result;self.cache_bytes+=len(result[0])
					while len(self.cache)>self.MAX_CACHE_TILES or self.cache_bytes>self.MAX_CACHE_BYTES:
						_,old=self.cache.popitem(last=False);self.cache_bytes-=len(old[0])
			except Exception as error:
				if isinstance(error,BrokenProcessPool):
					self.pool.shutdown(wait=False,cancel_futures=True)
					self.pool=ProcessPoolExecutor(max_workers=1,mp_context=multiprocessing.get_context('spawn'))
					self.scan_pending=False;self.force=True
				message=str(error)[:1000] or type(error).__name__
				if job[0]=='scan':self.error=message
				else:self.failed[job[1]]=message
			self.future=None;self.job=None
			self.wake()
		try:
			if self.scan_pending:
				self.future=self.pool.submit(self.scan,str(self.path),self.force)
				self.job=('scan',None,self.version);self.scan_pending=False;self.force=False
			elif self.info is not None:
				wanted=dict.fromkeys(tile for values in self.requests.values() for tile in values)
				for tile in wanted:
					if tile in self.cache or tile in self.failed:continue
					self.future=self.pool.submit(self.render,tile);self.job=('tile',tile,self.version);break
		except RuntimeError as error:self.error=str(error)[:1000]

	def close(self) -> None:
		"""Close the PDF service and release its resources."""
		if self.closed:return
		self.closed=True
		if self.future is not None:self.future.cancel()
		self.pool.shutdown(wait=False,cancel_futures=True)
		self.future=None;self.job=None
		self.requests.clear();self.cache.clear();self.failed.clear();self.cache_bytes=0
