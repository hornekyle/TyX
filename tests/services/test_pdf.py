"""MuPDF rendering, snapshot reloads and process-isolated tile delivery."""
from __future__ import annotations
from pathlib import Path
import time
from io import BytesIO
import pymupdf
from PIL import Image
import pytest
from tyx.services.pdf import PdfService, scan_pdf, render_tile


def make_pdf(path: Path, count: int=3, color: tuple[float,float,float]=(1,0,0)) -> None:
	"""Create a PDF test fixture.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	count : int, optional
		Number of values to process or retain.
	color : tuple[float, float, float], optional
		Color assigned to the requested display role.
	"""
	with pymupdf.open() as pdf:
		for number in range(count):
			page=pdf.new_page(width=300,height=400)
			page.draw_rect(page.rect,color=color,fill=color)
			page.insert_text((30,50),f'Page {number+1}')
		pdf.save(path)


def test_stable_snapshot_and_tiled_rendering_survive_replacement(tmp_path: Path) -> None:
	"""Verify stable snapshot and tiled rendering survive replacement.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.pdf';make_pdf(path)
	info=scan_pdf(str(path),True)
	assert info.sizes==((300.0,400.0),)*3
	assert scan_pdf(str(path)) is None
	png,x,y=render_tile((0,2,512,512))
	with Image.open(BytesIO(png)) as image:assert image.width<=512 and image.height<=512
	assert (x,y)==(512,512)
	path.write_bytes(b'not a PDF')
	with pytest.raises(Exception):scan_pdf(str(path))
	assert render_tile((0,1,0,0))[0]
	replacement=tmp_path/'replacement.pdf';make_pdf(replacement,2,(0,1,0));replacement.replace(path)
	assert len(scan_pdf(str(path)).sizes)==2


def test_pdf_service_process_watch_and_cache(tmp_path: Path) -> None:
	"""Verify PDF service process watch and cache.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'sample.pdf';make_pdf(path)
	service=PdfService(path);owner=object()
	try:
		deadline=time.monotonic()+15
		while service.info is None and time.monotonic()<deadline:service.poll();time.sleep(.02)
		assert service.info is not None and not service.error
		key=(0,1.0,0,0);service.request(owner,(key,));deadline=time.monotonic()+10
		while key not in service.cache and time.monotonic()<deadline:service.poll();time.sleep(.02)
		assert service.cache[key][0]
		before=service.version;replacement=tmp_path/'new.pdf';make_pdf(replacement,5);replacement.replace(path)
		deadline=time.monotonic()+10
		while service.version==before and time.monotonic()<deadline:service.poll();time.sleep(.02)
		assert len(service.info.sizes)==5 and service.version>before
		assert not service.cache
	finally:service.close()


def test_tiles_match_rotated_page_pixels_at_fractional_zoom(tmp_path: Path) -> None:
	"""Verify tiles match rotated page pixels at fractional zoom.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'rotated.pdf'
	with pymupdf.open() as pdf:
		page=pdf.new_page(width=600,height=800)
		page.draw_rect((0,0,300,400),fill=(1,0,0))
		page.draw_rect((300,400,600,800),fill=(0,0,1))
		page.set_rotation(90);pdf.save(path)
	assert scan_pdf(str(path),True).sizes==((800.0,600.0),)
	with pymupdf.open(path) as pdf:
		pix=pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.3,1.3),alpha=False)
		full=Image.open(BytesIO(pix.tobytes('png'))).convert('RGB')
	for x,y in ((0,0),(512,0),(512,512)):
		png,px,py=render_tile((0,1.3,x,y))
		with Image.open(BytesIO(png)) as image:
			assert image.convert('RGB').tobytes()==full.crop((px,py,px+image.width,py+image.height)).tobytes()


def make_bookmarked_pdf(path: Path, title: str='Details α') -> None:
	"""Create a bookmarked PDF test fixture.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	title : str, optional
		Title shown for the dialog, document or navigation item.
	"""
	with pymupdf.open() as pdf:
		for _ in range(4):pdf.new_page(width=300,height=700)
		pdf.set_toc([[1,'Introduction',1],[2,title,3],[1,'End',4],[1,'External',-1,{'kind':pymupdf.LINK_URI,'uri':'https://example.test'}]])
		pdf.save(path)


def test_pdf_snapshot_contains_nested_bookmarks_and_reload_updates_them(tmp_path: Path) -> None:
	"""Verify PDF snapshot contains nested bookmarks and reload updates them.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'bookmarks.pdf';make_bookmarked_pdf(path)
	info=scan_pdf(str(path),True)
	assert [(item.level,item.title,item.page) for item in info.bookmarks]==[(1,'Introduction',0),(2,'Details α',2),(1,'End',3),(1,'External',None)]
	assert info.bookmarks[1].position is not None
	replacement=tmp_path/'replacement.pdf';make_bookmarked_pdf(replacement,'Changed');replacement.replace(path)
	assert scan_pdf(str(path)).bookmarks[1].title=='Changed'


def make_linked_pdf(path: Path, rotated: bool=False) -> None:
	"""Create a linked PDF test fixture.

	Parameters
	----------
	path : Path
		Filesystem path of the file or directory being processed.
	rotated : bool, optional
		Whether to enable rotated for this operation.
	"""
	with pymupdf.open() as pdf:
		for _ in range(3):pdf.new_page(width=300,height=500)
		page=pdf[0]
		page.insert_text((20,45),'Go to page three')
		page.insert_link({'kind':pymupdf.LINK_GOTO,'from':pymupdf.Rect(20,30,160,60),'page':2,'to':pymupdf.Point(15,150)})
		page.insert_link({'kind':pymupdf.LINK_URI,'from':pymupdf.Rect(20,80,160,110),'uri':'https://example.test'})
		page.insert_link({'kind':pymupdf.LINK_GOTOR,'from':pymupdf.Rect(20,130,160,160),'file':'outside.pdf','page':0})
		pdf[2].insert_link({'kind':pymupdf.LINK_GOTO,'from':pymupdf.Rect(20,200,160,230),'page':0,'to':pymupdf.Point(0,0)})
		if rotated:pdf[0].set_rotation(90);pdf[2].set_rotation(90)
		pdf.save(path)


@pytest.mark.parametrize('rotated',[False,True])
def test_pdf_links_are_internal_only_and_match_rotated_render_coordinates(tmp_path: Path,rotated: bool) -> None:
	"""Verify PDF links are internal only and match rotated render coordinates.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	rotated : bool
		Whether to enable rotated for this operation.
	"""
	path=tmp_path/'linked.pdf';make_linked_pdf(path,rotated)
	info=scan_pdf(str(path),True)
	assert len(info.links)==3 and len(info.links[0])==1 and not info.links[1]
	link=info.links[0][0];assert link.page==2
	assert link.rect==((440.0,20.0,470.0,160.0) if rotated else (20.0,30.0,160.0,60.0))
	assert link.position==((350.0,15.0) if rotated else (15.0,150.0))
	assert info.links[2][0].page==0


def test_pdf_named_page_actions_resolve_within_current_document(tmp_path: Path) -> None:
	"""Verify PDF named page actions resolve within current document.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'actions.pdf'
	with pymupdf.open() as pdf:
		for _ in range(3):pdf.new_page()
		page=pdf[1]
		for index,action in enumerate(('NextPage','PrevPage','FirstPage','LastPage')):
			page.insert_link({'kind':pymupdf.LINK_GOTO,'from':pymupdf.Rect(10,index*40+10,80,index*40+35),'page':0})
			page=pdf.reload_page(page)
			xref=page.get_links()[-1]['xref']
			pdf.xref_set_key(xref,'A',f'<</S /Named /N /{action}>>')
			page=pdf.reload_page(page)
		pdf.save(path)
	info=scan_pdf(str(path),True)
	assert [link.page for link in info.links[1]]==[2,0,0,2]
