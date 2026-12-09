"""Image canvas using shared tiled geometry, scrolling and debounced zoom."""
from __future__ import annotations
from tkinter import ttk
from tyx.ui.pdf.pane import PdfPane
from tyx.ui.icons import IconButton
from tyx.ui.toolbar import Tooltip
from tyx.settings.zoom import ZOOM_STEP


class ImagePane(PdfPane):
	PIXELS_PER_UNIT=1
	LOADING_MESSAGE='Loading image…'

	def create_controls(self, toolbar: ttk.Frame) -> None:
		"""Place image controls alongside the shared splitting controls.

		Parameters
		----------
		toolbar : tkinter.ttk.Frame
			Per-view header control slot.
		"""
		tools=self.controls=ttk.Frame(toolbar);tools.pack(side='left',fill='x',expand=True)
		self.reload_button=IconButton(tools,text='',padding=1,icon_action='reset',command=self.service.reload)
		self.reload_button.pack(side='left');Tooltip(self.reload_button,'Reload image')
		self.zoom_entry=ttk.Combobox(tools,textvariable=self.zoom_mode,width=10,values=('Fit page','Fit height','Fit width',*(f'{100+i*ZOOM_STEP}%' for i in range(-3,4))))
		self.zoom_entry.pack(side='left',padx=6);Tooltip(self.zoom_entry,'Zoom: fit mode or percentage; 100% is one image pixel per screen pixel')
		self.zoom_entry.bind('<<ComboboxSelected>>',self.zoom_changed);self.zoom_entry.bind('<Return>',self.zoom_changed)
		self.count=ttk.Label(tools,text='');self.count.pack(side='left',padx=3)

	def update_count(self) -> None:
		"""Show native dimensions and first-frame information."""
		info=self.service.info
		if info is None:return
		width,height=info.sizes[0];frames=getattr(info,'frames',1)
		text=f'{width:g} × {height:g} px · {getattr(info,"format","")}'
		if frames>1:text+=f' · first of {frames} frames'
		self.count.configure(text=text)
