"""PDF page packing and fit geometry without a GUI or native renderer."""
from __future__ import annotations
import pytest
from tyx.core.pdf_layout import page_layout


def test_adaptive_rows_fit_as_many_pages_as_the_width_allows() -> None:
	"""Verify adaptive rows fit as many pages as the width allows."""
	sizes=((200.0,300.0),)*7
	layout=page_layout(sizes,900,600,'100%',100,True)
	assert layout.rows==((0,1,2),(3,4,5),(6,))
	assert layout.pages[3].y>layout.pages[0].y
	assert len(page_layout(sizes,600,600,'100%',100,True).rows[0])==2
	assert all(len(row)==1 for row in page_layout(sizes,900,600,'100%',100,False).rows)
	assert [box.page for box in layout.visible(layout.pages[3].y,layout.pages[3].y+20)]==[3,4,5]


@pytest.mark.parametrize('mode',['Fit page','Fit width','Fit height'])
def test_fit_respects_mixed_page_sizes(mode: str) -> None:
	"""Verify fit respects mixed page sizes.

	Parameters
	----------
	mode : str
		Selected operating or presentation mode.
	"""
	layout=page_layout(((300,600),(600,300)),800,700,mode,100,True)
	if mode in ('Fit page','Fit width'):assert max(page.width for page in layout.pages)<=768
	if mode in ('Fit page','Fit height'):assert max(page.height for page in layout.pages)<=668
	assert layout.scale>0
