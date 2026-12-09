"""Stable image snapshots, intrinsic sizing, alpha and bounded rendering."""
from __future__ import annotations
from io import BytesIO
from pathlib import Path
import time
import pytest
from PIL import Image, ImageChops
from tyx.services.images import ImageService, scan_image, render_image_tile


def make_image(path: Path, size: tuple[int,int]=(800,600), color: str='red') -> None:
	"""Create a image test fixture.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	size : tuple[int, int], optional
		Requested size of the value or rendered resource.
	color : str, optional
		Color assigned to the requested display role.
	"""
	with Image.new('RGB',size,color) as image:
		if path.suffix.lower()=='.ico':image.save(path,sizes=[size])
		else:image.save(path)


@pytest.mark.parametrize('suffix',['png','jpg','webp','bmp','tiff','gif','ico'])
def test_raster_formats_have_pixel_dimensions_and_bounded_tiles(tmp_path: Path,suffix: str) -> None:
	"""Verify raster formats have pixel dimensions and bounded tiles.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	suffix : str
		Trailing content or identifier suffix retained by the operation.
	"""
	path=tmp_path/('image.'+suffix);make_image(path,(64,48))
	info=scan_image(str(path),True)
	assert info.sizes==((64.0,48.0),) and info.format
	png,x,y=render_image_tile((0,10,512,0))
	with Image.open(BytesIO(png)) as image:assert image.size==(128,480)
	assert (x,y)==(512,0) and scan_image(str(path)) is None


def test_svg_vector_tiles_are_crisp_at_high_zoom_and_keep_transparency(tmp_path: Path) -> None:
	"""Verify SVG vector tiles are crisp at high zoom and keep transparency.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'image.svg';path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200"><rect width="150" height="200" fill="red"/></svg>')
	assert scan_image(str(path),True).sizes==((300.0,200.0),)
	png,x,y=render_image_tile((0,4,512,0))
	with Image.open(BytesIO(png)) as image:
		assert image.size==(512,512) and image.getpixel((0,20))==(255,0,0)
		assert image.getpixel((200,20)) in ((255,255,255),(227,227,227))


def test_transparency_is_composited_on_reusable_checkerboard(tmp_path: Path) -> None:
	"""Verify transparency is composited on reusable checkerboard.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'alpha.png'
	with Image.new('RGBA',(64,48),(255,0,0,0)) as image:image.save(path)
	scan_image(str(path),True);png,_,_=render_image_tile((0,1,0,0))
	with Image.open(BytesIO(png)) as image:
		assert image.getpixel((0,0))==(255,255,255) and image.getpixel((16,0))==(227,227,227)


def test_exif_orientation_and_first_animation_frame(tmp_path: Path) -> None:
	"""Verify exif orientation and first animation frame.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'rotated.jpg'
	with Image.new('RGB',(80,40),'red') as image:
		exif=Image.Exif();exif[274]=6;image.save(path,exif=exif)
	assert scan_image(str(path),True).sizes==((40.0,80.0),)
	path=tmp_path/'animation.gif'
	with Image.new('RGB',(32,24),'red') as first,Image.new('RGB',(32,24),'blue') as second:
		first.save(path,save_all=True,append_images=[second],duration=100,loop=0)
	assert scan_image(str(path),True).frames==2
	png,_,_=render_image_tile((0,1,0,0))
	with Image.open(BytesIO(png)) as image:assert image.getpixel((10,10))==(255,0,0)


def test_failed_reload_retains_previous_image_and_success_updates_size(tmp_path: Path) -> None:
	"""Verify failed reload retains previous image and success updates size.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'image.png';make_image(path,(80,60));scan_image(str(path),True)
	before=render_image_tile((0,1,0,0));path.write_bytes(b'not an image')
	with pytest.raises(Exception):scan_image(str(path))
	assert render_image_tile((0,1,0,0))==before
	replacement=tmp_path/'new.png';make_image(replacement,(100,70),'blue');replacement.replace(path)
	assert scan_image(str(path)).sizes==((100.0,70.0),)


def test_image_service_process_updates_external_replacement(tmp_path: Path) -> None:
	"""Verify image service process updates external replacement.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'image.png';make_image(path,(80,60));service=ImageService(path);owner=object()
	try:
		deadline=time.monotonic()+15
		while service.info is None and time.monotonic()<deadline:service.poll();time.sleep(.02)
		assert service.info is not None and not service.error
		key=(0,1.0,0,0);service.request(owner,(key,));deadline=time.monotonic()+10
		while key not in service.cache and time.monotonic()<deadline:service.poll();time.sleep(.02)
		assert key in service.cache
		version=service.version;replacement=tmp_path/'new.png';make_image(replacement,(100,70),'blue');replacement.replace(path)
		deadline=time.monotonic()+10
		while service.version==version and time.monotonic()<deadline:service.poll();time.sleep(.02)
		assert service.info.sizes==((100.0,70.0),) and service.version>version
	finally:service.close()


def test_image_rejects_excessive_decode_sizes(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify image rejects excessive decode sizes.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	from tyx.services import images
	path=tmp_path/'image.png';make_image(path,(32,24));monkeypatch.setattr(images,'MAX_PIXELS',10)
	with pytest.raises(ValueError,match='decoding limit'):scan_image(str(path),True)


def test_fractional_raster_tiles_match_full_resize_within_rounding(tmp_path: Path) -> None:
	"""Verify fractional raster tiles match full resize within rounding.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'pattern.png'
	with Image.new('RGB',(803,607)) as image:
		image.putdata([((x*13)%256,(y*17)%256,(x+y)%256) for y in range(607) for x in range(803)])
		image.save(path);expected=image.convert('RGBA').resize((563,425),Image.Resampling.LANCZOS).convert('RGB')
	try:
		scan_image(str(path),True)
		for x in (0,512):
			png,px,py=render_image_tile((0,.7,x,0))
			with Image.open(BytesIO(png)) as tile:
				assert (px,py)==(x,0)
				with expected.crop((x,0,x+tile.width,tile.height)) as reference:
					with ImageChops.difference(tile,reference) as difference:
						assert max(high for low,high in difference.getextrema())<=1
	finally:expected.close()


def test_svg_is_compiled_with_typst_and_never_opened_as_svg_in_mupdf(tmp_path: Path,monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify SVG is compiled with Typst and never opened as SVG in mupdf.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	import typst
	import pymupdf
	path=tmp_path/'styled.svg'
	path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200"><style>.paint {fill: #ff0000}</style><defs><clipPath id="cut"><rect width="120" height="200"/></clipPath></defs><rect class="paint" width="300" height="200" clip-path="url(#cut)"/></svg>')
	compiled=[];opened=[];compile=typst.compile;open_document=pymupdf.open
	def compile_svg(source: object,**options: object) -> object:
		"""Compile the SVG.

		Parameters
		----------
		source : object
			Source text or source resource consumed by the operation.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		compiled.append((source,options));return compile(source,**options)
	def open_pdf(*args: object,**options: object) -> object:
		"""Open the PDF.

		Parameters
		----------
		*args : tuple, optional
			Additional positional values supplied by the caller.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		opened.append(options.get('filetype'));return open_document(*args,**options)
	monkeypatch.setattr(typst,'compile',compile_svg);monkeypatch.setattr(pymupdf,'open',open_pdf)
	info=scan_image(str(path),True);assert info.sizes==((300.0,200.0),)
	assert len(compiled)==1 and compiled[0][0]['snapshot.svg']==path.read_bytes()
	assert compiled[0][1]['format']=='pdf' and opened==['pdf']
	for scale in (1,2):
		png,_,_=render_image_tile((0,scale,0,0))
		with Image.open(BytesIO(png)) as image:
			assert image.getpixel((40,40))==(255,0,0)
			assert image.getpixel((int(150*scale),40)) in ((255,255,255),(227,227,227))
	assert len(compiled)==1  # Zoom tiles reuse the compiled vector snapshot.


@pytest.mark.parametrize('size,expected',[('width="2in" height="1in"',(192.0,96.0)),('viewBox="0 0 300 200"',(300.0,200.0))])
def test_typst_svg_dimensions_use_css_pixel_units(tmp_path: Path,size: str,expected: tuple[float,float]) -> None:
	"""Verify Typst SVG dimensions use css pixel units.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	size : str
		Requested size of the value or rendered resource.
	expected : tuple[float, float]
		Test case expected supplied to this regression check.
	"""
	path=tmp_path/'sized.svg';path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {size}><rect width="80" height="60" fill="red"/></svg>')
	assert scan_image(str(path),True).sizes==(expected,)


def test_bad_svg_reload_retains_previous_typst_snapshot(tmp_path: Path) -> None:
	"""Verify bad SVG reload retains previous Typst snapshot.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'valid.svg';path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="60"><rect width="80" height="60" fill="red"/></svg>')
	scan_image(str(path),True);before=render_image_tile((0,1,0,0));path.write_text('<svg broken')
	with pytest.raises(Exception):scan_image(str(path))
	assert render_image_tile((0,1,0,0))==before
