"""Pixel-sized raster and SVG snapshots rendered as bounded worker tiles."""
from __future__ import annotations
from dataclasses import dataclass
from io import BytesIO
import math
from pathlib import Path
from typing import Any, cast
from PIL import Image, ImageDraw, ImageOps
from tyx.services.compilation import preview_fonts
from tyx.services.pdf import PdfInfo, PdfService, Tile, TILE_SIZE, file_stamp


@dataclass(frozen=True)
class ImageInfo(PdfInfo):
	format: str=''
	frames: int=1


_worker_image: Image.Image | None=None
_worker_svg: Any=None
_worker_path=''
_worker_info: ImageInfo | None=None
_checker: Image.Image | None=None
MAX_PIXELS=64*1024*1024
MAX_SOURCE_BYTES=256*1024*1024



def compile_svg(data: bytes) -> bytes:
	"""Interpret SVG through python-typst and retain a vector PDF snapshot.

	Parameters
	----------
	data : bytes
		Stable original SVG bytes, supplied as a virtual input file.

	Returns
	-------
	bytes
		Transparent, naturally sized single-page PDF for tiled display.
	"""
	import typst
	source=b'#set page(width: auto, height: auto, margin: 0pt, fill: none)\n#image("snapshot.svg")'
	output: object=cast(Any,typst).compile({'main.typ':source,'snapshot.svg':data},format='pdf',font_paths=preview_fonts())
	if not isinstance(output,bytes):raise TypeError('Typst returned an invalid SVG compilation result.')
	return output


def scan_image(path: str, force: bool=False) -> ImageInfo | None:
	"""Read an immutable first-frame snapshot without keeping the file open.

	Parameters
	----------
	path : str
		Local raster or SVG filename.
	force : bool, optional
		Reload even when its signature is unchanged.

	Returns
	-------
	ImageInfo or None
		Native pixel dimensions and format, or no metadata change.
	"""
	global _worker_image,_worker_svg,_worker_path,_worker_info
	stamp=file_stamp(path)
	if not force and path==_worker_path and _worker_info is not None and stamp==_worker_info.stamp:return None
	if stamp[1]>MAX_SOURCE_BYTES:raise ValueError('Image source exceeds 256 MiB.')
	data=Path(path).read_bytes()
	if file_stamp(path)!=stamp:raise ValueError('Image is being updated; retrying.')
	image=None;svg=None;frames=1
	try:
		if Path(path).suffix.lower()=='.svg':
			import pymupdf
			svg=pymupdf.open(stream=compile_svg(data),filetype='pdf')
			if svg.page_count!=1:raise ValueError('SVG rendering produced multiple pages.')
			page=svg[0]
			# Typst measures CSS pixels at 96 dpi; PDF page bounds are in points.
			width,height=float(page.rect.width)*96/72,float(page.rect.height)*96/72;kind='SVG'
			if any(not math.isfinite(value) or not 0<value<=1_000_000 for value in (width,height)):raise ValueError('SVG dimensions are invalid or too large.')
		else:
			with Image.open(BytesIO(data)) as source:
				if source.width*source.height>MAX_PIXELS:raise ValueError('Image exceeds the 64-megapixel decoding limit.')
				kind=source.format or Path(path).suffix[1:].upper();frames=getattr(source,'n_frames',1)
				if source.getexif().get(274,1) in (2,3,4,5,6,7,8):
					with ImageOps.exif_transpose(source) as oriented:image=oriented.convert('RGBA')
				else:image=source.convert('RGBA')
				width,height=image.size
		info=ImageInfo(stamp,((float(width),float(height)),),format=kind,frames=frames)
	except Exception:
		if image is not None:image.close()
		if svg is not None:svg.close()
		raise
	if _worker_image is not None:_worker_image.close()
	if _worker_svg is not None:_worker_svg.close()
	_worker_image=image;_worker_svg=svg;_worker_path=path;_worker_info=info
	return info


def checkerboard() -> Image.Image:
	"""Reuse one opaque checker tile for transparent image backgrounds.

	Returns
	-------
	PIL.Image.Image
		Reusable RGBA checkerboard aligned to 512-pixel tile boundaries.
	"""
	global _checker
	if _checker is None:
		_checker=Image.new('RGBA',(TILE_SIZE,TILE_SIZE),'#ffffff');draw=ImageDraw.Draw(_checker)
		for y in range(0,TILE_SIZE,16):
			for x in range(0,TILE_SIZE,16):
				if (x//16+y//16)%2:draw.rectangle((x,y,x+15,y+15),fill='#e3e3e3')
	return _checker


def render_image_tile(tile: Tile) -> tuple[bytes,int,int]:
	"""Rasterize only the requested region at its current display scale.

	Parameters
	----------
	tile : tuple
		Single image index, scale and pixel tile origin.

	Returns
	-------
	tuple of bytes and int
		PNG tile bytes and its pixel origin.
	"""
	if _worker_info is None:raise ValueError('Image is not loaded.')
	page,scale,x,y=tile
	if page!=0 or not math.isfinite(scale) or scale<=0 or x<0 or y<0:raise ValueError('Invalid image tile.')
	width,height=_worker_info.sizes[0]
	w=min(TILE_SIZE,math.ceil(width*scale)-x);h=min(TILE_SIZE,math.ceil(height*scale)-y)
	if w<=0 or h<=0:raise ValueError('Image tile is outside the image.')
	if _worker_svg is not None:
		import pymupdf
		pdf_scale=scale*96/72
		clip=pymupdf.Rect(x/pdf_scale,y/pdf_scale,min((x+w)/pdf_scale,width*72/96),min((y+h)/pdf_scale,height*72/96))
		pix=_worker_svg[0].get_pixmap(matrix=pymupdf.Matrix(pdf_scale,pdf_scale),clip=clip,alpha=True)
		with Image.open(BytesIO(pix.tobytes('png'))) as source:art=source.convert('RGBA')
		if (pix.x,pix.y,art.width,art.height)!=(x,y,w,h):
			cropped=art.crop((x-pix.x,y-pix.y,x-pix.x+w,y-pix.y+h));art.close();art=cropped
	else:
		if _worker_image is None:raise ValueError('Image is not loaded.')
		step_x=width/math.ceil(width*scale);step_y=height/math.ceil(height*scale)
		box=(x*step_x,y*step_y,min(width,(x+w)*step_x),min(height,(y+h)*step_y))
		art=_worker_image.resize((w,h),Image.Resampling.LANCZOS,box=box)
	try:
		with checkerboard().crop((0,0,*art.size)) as background:
			background.alpha_composite(art);output=BytesIO();background.convert('RGB').save(output,format='PNG')
		return output.getvalue(),x,y
	finally:art.close()


class ImageService(PdfService):
	"""Reuse the serialized, bounded tile queue and external-change monitor.

	Parameters
	----------
	path : pathlib.Path
		Image to view without changing its bytes.
	"""
	scan=staticmethod(scan_image)
	render=staticmethod(render_image_tile)
