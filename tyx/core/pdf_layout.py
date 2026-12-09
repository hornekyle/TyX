"""Page geometry for read-only PDF views, independent of rendering and Tk."""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_right


@dataclass(frozen=True)
class PageBox:
	page: int
	x: float
	y: float
	width: float
	height: float
	row: int


@dataclass(frozen=True)
class PdfLayout:
	pages: tuple[PageBox,...]
	rows: tuple[tuple[int,...],...]
	row_tops: tuple[float,...]
	width: float
	height: float
	scale: float

	def visible(self, top: float, bottom: float) -> tuple[PageBox,...]:
		"""Return page rectangles intersecting the visible viewport.

		Parameters
		----------
		top : float
			Upper boundary of the affected display region.
		bottom : float
			Lower boundary of the affected display region.

		Returns
		-------
		tuple[PageBox, ...]
			Page rectangles intersecting the visible viewport.
		"""
		first=max(0,bisect_right(self.row_tops,top)-1)
		last=bisect_right(self.row_tops,bottom)
		return tuple(self.pages[page] for row in self.rows[first:last] for page in row if self.pages[page].y+self.pages[page].height>top)


def page_layout(sizes: tuple[tuple[float,float],...], width: float, height: float, zoom: str, percent: float, multiple: bool, gap: float=16, pixels_per_unit: float=96/72) -> PdfLayout:
	"""Fit pages and greedily pack rows at the chosen display scale.

	Parameters
	----------
	sizes : tuple of tuple
		Rotated PDF page widths and heights in points.
	width : float
		Viewport width in pixels.
	height : float
		Viewport height in pixels.
	zoom : str
		Fit page, Fit height, Fit width, or a custom percentage mode.
	percent : float
		Custom magnification; 100 percent maps 72 points to 96 pixels.
	multiple : bool
		Allow as many pages per row as fit at the selected scale.
	gap : float, optional
		Page spacing and outer margin in pixels. Defaults to 16.
	pixels_per_unit : float, optional
		Native pixel scale at 100 percent; use 1 for image dimensions.

	Returns
	-------
	PdfLayout
		Page boxes and row membership for the whole document.
	"""
	if not sizes:return PdfLayout((),(),(),max(1,width),max(1,height),1)
	available=max(1,width-2*gap);vertical=max(1,height-2*gap)
	wide=max(w for w,h in sizes);tall=max(h for w,h in sizes)
	scale={'Fit width':available/wide,'Fit height':vertical/tall,'Fit page':min(available/wide,vertical/tall)}.get(zoom,percent*pixels_per_unit/100)
	scale=max(.001,scale)
	rows: list[tuple[int,...]]=[];current: list[int]=[];used=0.0
	for page,(w,h) in enumerate(sizes):
		if current and (not multiple or used+gap+w*scale>available):
			rows.append(tuple(current));current=[];used=0
		if current:used+=gap
		current.append(page);used+=w*scale
	if current:rows.append(tuple(current))
	boxes: list[PageBox]=[];tops: list[float]=[];y=gap
	canvas_width=max(width,max(sum(sizes[p][0]*scale for p in row)+gap*(len(row)+1) for row in rows))
	for number,row in enumerate(rows):
		tops.append(y)
		row_width=sum(sizes[p][0]*scale for p in row)+gap*(len(row)-1)
		x=max(gap,(canvas_width-row_width)/2)
		for page in row:
			w,h=sizes[page];boxes.append(PageBox(page,x,y,w*scale,h*scale,number));x+=w*scale+gap
		y+=max(sizes[p][1]*scale for p in row)+gap
	return PdfLayout(tuple(boxes),tuple(rows),tuple(tops),canvas_width,max(height,y),scale)
