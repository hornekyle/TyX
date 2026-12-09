"""Provide a BeOS-inspired ttk theme with programmatically drawn assets.

Embedded BeOS-inspired ttk theme with original, programmatically drawn
assets.

The theme is registered per Tcl interpreter and never changes the active
theme on registration. It inherits generic layout primitives from Tk's
portable clam engine, with its own images, palette and state maps. No
external theme packages, fonts, or BeOS artwork are required.
"""
from __future__ import annotations
from typing import Sequence, TYPE_CHECKING

if TYPE_CHECKING:
	from tkinter import ttk


from PIL import Image, ImageDraw, ImageTk


THEME_NAME = 'BeOS'
PANEL = '#d8d8d8'
INK = '#202020'
BLUE = '#336699'
YELLOW = '#ffcb00'
DISABLED = '#858585'


def _gradient(size: tuple[int, int], top: str, bottom: str) -> Image.Image:
	"""Return the gradient for the beos.

	Parameters
	----------
	size : tuple[int, int]
		Requested size of the value or rendered resource.
	top : str
		Upper boundary of the affected display region.
	bottom : str
		Lower boundary of the affected display region.

	Returns
	-------
	Image.Image
		The gradient for the beos.
	"""
	image = Image.new('RGBA',size)
	draw = ImageDraw.Draw(image)
	a,b = tuple(bytes.fromhex(top.lstrip('#'))),tuple(bytes.fromhex(bottom.lstrip('#')))
	for y in range(size[1]):
		fraction = y/max(1,size[1]-1)
		color = tuple(round(x+(z-x)*fraction) for x,z in zip(a,b))
		draw.line((0,y,size[0]-1,y),fill=color)
	return image


def _bevel(size: tuple[int, int]=(25,25), *, pressed: bool=False, focus: bool=False, disabled: bool=False, gold: bool=False) -> Image.Image:
	"""Return the bevel for the beos.

	Parameters
	----------
	size : tuple[int, int], optional
		Requested size of the value or rendered resource.
	pressed : bool, optional
		Whether to enable pressed for this operation.
	focus : bool, optional
		Whether to enable focus for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.
	gold : bool, optional
		Whether to enable gold for this operation.

	Returns
	-------
	Image.Image
		The bevel for the beos.
	"""
	if gold:
		top,bottom = '#ffe986','#edb900'
	elif disabled:
		top,bottom = '#dfdfdf','#d4d4d4'
	elif pressed:
		top,bottom = '#b8b8b8','#cecece'
	else:
		top,bottom = '#f1f1f1','#d2d2d2'
	image = _gradient(size,top,bottom)
	draw = ImageDraw.Draw(image)
	w,h = size
	# A uniform center stretches cleanly with ttk's nine-slice image tiling.
	draw.rectangle((0,3,w-1,h-4),fill=image.getpixel((w//2,h//2)))
	draw.rounded_rectangle((0,0,w-1,h-1),radius=2,outline=BLUE if focus else '#8b8b8b' if disabled else '#686868')
	light,dark = ('#939393','#eeeeee') if pressed else ('#fff7c7','#a17a00') if gold else ('#ffffff','#a4a4a4')
	draw.line((2,1,w-3,1),fill=light)
	draw.line((1,2,1,h-3),fill=light)
	draw.line((2,h-2,w-3,h-2),fill=dark)
	draw.line((w-2,2,w-2,h-3),fill=dark)
	if focus:
		draw.rectangle((1,1,w-2,h-2),outline=BLUE)
	return image


def _field(*, focus: bool=False, disabled: bool=False) -> Image.Image:
	"""Return the field for the beos.

	Parameters
	----------
	focus : bool, optional
		Whether to enable focus for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.

	Returns
	-------
	Image.Image
		The field for the beos.
	"""
	image = Image.new('RGBA',(15,15),'#e4e4e4' if disabled else '#ffffff')
	draw = ImageDraw.Draw(image)
	draw.rectangle((0,0,14,14),outline=BLUE if focus else '#8d8d8d')
	draw.line((1,1,13,1),fill=BLUE if focus else '#b2b2b2')
	draw.line((1,1,1,13),fill=BLUE if focus else '#b2b2b2')
	return image


def _indicator(*, radio: bool=False, selected: bool=False, focus: bool=False, disabled: bool=False, alternate: bool=False) -> Image.Image:
	"""Return the indicator for the beos.

	Parameters
	----------
	radio : bool, optional
		Whether to enable radio for this operation.
	selected : bool, optional
		Items or identifiers selected for the operation.
	focus : bool, optional
		Whether to enable focus for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.
	alternate : bool, optional
		Whether to enable alternate for this operation.

	Returns
	-------
	Image.Image
		The indicator for the beos.
	"""
	image = Image.new('RGBA',(17,17),(0,0,0,0))
	draw = ImageDraw.Draw(image)
	shape = draw.ellipse if radio else draw.rectangle
	shape((2,2,14,14),fill='#e4e4e4' if disabled else '#ffffff',outline=BLUE if focus else '#777777')
	if radio:
		draw.arc((3,3,13,13),180,270,fill='#b0b0b0',width=1)
		if selected: draw.ellipse((6,6,10,10),fill=DISABLED if disabled else INK)
	else:
		draw.line((3,3,13,3),fill='#bbbbbb')
		if selected:
			draw.line((4,8,7,11,12,5),fill=DISABLED if disabled else INK,width=2)
		elif alternate:
			draw.rectangle((5,7,11,9),fill=DISABLED if disabled else INK)
	return image


def _arrow(direction: str, *, pressed: bool=False, disabled: bool=False, size: tuple[int, int]=(17,17)) -> Image.Image:
	"""Return the arrow for the beos.

	Parameters
	----------
	direction : str
		Direction of traversal, movement or replay.
	pressed : bool, optional
		Whether to enable pressed for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.
	size : tuple[int, int], optional
		Requested size of the value or rendered resource.

	Returns
	-------
	Image.Image
		The arrow for the beos.
	"""
	image = _bevel(size,pressed=pressed,disabled=disabled)
	image.alpha_composite(_arrow_glyph(direction,disabled=disabled,size=size))
	return image


def _arrow_glyph(direction: str, *, disabled: bool=False, size: tuple[int, ...]=(17,17)) -> Image.Image:
	"""Keep arrow artwork separate from resizable button backgrounds.

	Parameters
	----------
	direction : {'up', 'down', 'left', 'right'}
		Direction of the arrow artwork.
	disabled : bool, optional
		Use the disabled control palette for the glyph. Defaults to
		``False``.
	size : tuple of int, optional
		Width and height of the requested glyph, in pixels.

	Returns
	-------
	PIL.Image.Image
		Arrow bitmap at the requested pixel size.
	"""
	image = Image.new('RGBA',size,(0,0,0,0))
	draw = ImageDraw.Draw(image)
	x,y = size[0]//2,size[1]//2
	points = {'up':[(x-3,y+2),(x,y-2),(x+3,y+2)],'down':[(x-3,y-2),(x,y+2),(x+3,y-2)],
		'left':[(x+2,y-3),(x-2,y),(x+2,y+3)],'right':[(x-2,y-3),(x+2,y),(x-2,y+3)]}[direction]
	draw.polygon(points,fill=DISABLED if disabled else INK)
	return image


def _grip(vertical: bool) -> Image.Image:
	"""Return the grip for the beos.

	Parameters
	----------
	vertical : bool
		Whether to enable vertical for this operation.

	Returns
	-------
	Image.Image
		The grip for the beos.
	"""
	image = Image.new('RGBA',(17,17),(0,0,0,0))
	draw = ImageDraw.Draw(image)
	for offset in (-3,0,3):
		if vertical:
			draw.line((5,8+offset,11,8+offset),fill='#8a8a8a')
			draw.line((5,9+offset,11,9+offset),fill='#ffffff')
		else:
			draw.line((8+offset,5,8+offset,11),fill='#8a8a8a')
			draw.line((9+offset,5,9+offset,11),fill='#ffffff')
	return image


def _track(vertical: bool) -> Image.Image:
	"""Return the track for the beos.

	Parameters
	----------
	vertical : bool
		Whether to enable vertical for this operation.

	Returns
	-------
	Image.Image
		The track for the beos.
	"""
	width,height = (7,17) if vertical else (17,7)
	image = Image.new('RGBA',(width,height),'#bfbfbf')
	draw = ImageDraw.Draw(image)
	draw.rectangle((0,0,width-1,height-1),outline='#9a9a9a')
	draw.line((1,height-2,width-2,height-2),fill='#eeeeee')
	return image


def register_beos_theme(style: ttk.Style) -> str:
	"""Make BeOS available beside detected themes, retaining images on the root.

	Parameters
	----------
	style : tkinter.ttk.Style
		Style associated with the application's Tcl interpreter.

	Returns
	-------
	str
		Registered theme name, suitable for ``Style.theme_use``.
	"""
	if THEME_NAME in style.theme_names():
		return THEME_NAME
	images = {}
	settings = {}
	root = style.master

	def photo(name: str,image: Image.Image) -> ImageTk.PhotoImage:
		"""Return the photo for the register beos theme.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		image : Image.Image
			Image data or Tk image resource to display.

		Returns
		-------
		ImageTk.PhotoImage
			The photo for the register beos theme.
		"""
		images[name] = ImageTk.PhotoImage(image,master=root)
		return images[name]

	def element(name: str,base: Image.Image,states: Sequence[tuple[str, Image.Image]]=(),border: int=0,sticky: str='nsew') -> None:
		"""Define a themed ttk element and its associated image resources.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		base : Image.Image
			Base used by this operation.
		states : Sequence[tuple[str, Image.Image]], optional
			States used by this operation.
		border : int, optional
			Border used by this operation.
		sticky : str, optional
			Sticky used by this operation.
		"""
		spec = ['image',photo(name,base)]
		for n,(state,image) in enumerate(states):
			spec.append((*state.split(),photo(f'{name}.{n}',image)))
		spec.append({'border':border,'sticky':sticky})
		settings[name] = {'element create':tuple(spec)}

	def button_element(name: str) -> None:
		"""Define a themed button element and its image resources.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		"""
		element(name,_bevel(),[
			('disabled',_bevel(disabled=True)),('pressed',_bevel(pressed=True)),
			('focus',_bevel(focus=True)),('active',_bevel(focus=True))],border=3)

	button_element('BeOS.button')
	# Nine-slice only the blank button. A fixed, centered glyph must not be
	# part of the image's tiled center, especially in tall comboboxes.
	element('BeOS.combo.button',_bevel((17,17)),[
		('disabled',_bevel((17,17),disabled=True)),
		('pressed',_bevel((17,17),pressed=True))],border=3)
	element('BeOS.combo.downarrow',_arrow_glyph('down'),[
		('disabled',_arrow_glyph('down',disabled=True))],sticky='')
	element('BeOS.field',_field(),[('disabled',_field(disabled=True)),('focus',_field(focus=True))],border=2)
	element('BeOS.tab',_bevel(),[('disabled',_bevel(disabled=True)),('selected',_bevel(gold=True)),('active',_bevel(focus=True))],border=3)
	for name,radio in (('check',False),('radio',True)):
		element('BeOS.'+name,_indicator(radio=radio),[
			('disabled selected',_indicator(radio=radio,selected=True,disabled=True)),
			('disabled',_indicator(radio=radio,disabled=True)),
			('focus selected',_indicator(radio=radio,selected=True,focus=True)),
			('focus',_indicator(radio=radio,focus=True)),
			('selected',_indicator(radio=radio,selected=True)),
			('alternate',_indicator(radio=radio,alternate=True))],sticky='')
	for direction in ('up','down','left','right'):
		element('BeOS.'+direction+'arrow',_arrow(direction),[
			('disabled',_arrow(direction,disabled=True)),('pressed',_arrow(direction,pressed=True))])
	for direction in ('up','down'):
		element('BeOS.spin.'+direction+'arrow',_arrow(direction,size=(17,11)),[
			('disabled',_arrow(direction,size=(17,11),disabled=True)),('pressed',_arrow(direction,size=(17,11),pressed=True))])
	for orient in ('Horizontal','Vertical'):
		vertical = orient=='Vertical'
		element(f'BeOS.{orient}.thumb',_bevel((17,17)),[
			('disabled',_bevel((17,17),disabled=True)),('pressed',_bevel((17,17),pressed=True)),('active',_bevel((17,17),focus=True))],border=3)
		element(f'BeOS.{orient}.grip',_grip(vertical),sticky='')
		element(f'BeOS.{orient}.track',_track(vertical),border=2,sticky='ns' if vertical else 'ew')
		element(f'BeOS.{orient}.slider',_bevel((17,23) if not vertical else (23,17)),[
			('disabled',_bevel((17,23) if not vertical else (23,17),disabled=True)),
			('pressed',_bevel((17,23) if not vertical else (23,17),pressed=True)),
			('focus',_bevel((17,23) if not vertical else (23,17),focus=True))],border=3)

	settings.update({
		'.': {'configure':dict(background=PANEL,foreground=INK,font='TkDefaultFont',bordercolor='#888888',lightcolor='#ffffff',darkcolor='#a0a0a0',troughcolor='#bfbfbf',selectbackground=BLUE,selectforeground='#ffffff'),
		'map':{'foreground':[('disabled',DISABLED)]}},
		'TFrame': {'configure':dict(background=PANEL)},
		'TLabel': {'configure':dict(background=PANEL,foreground=INK)},
		'TLabelframe': {'configure':dict(background=PANEL,bordercolor='#9a9a9a',relief='groove',borderwidth=2)},
		'TLabelframe.Label': {'configure':dict(background=PANEL,foreground=INK)},
		'TButton': {'configure':dict(padding=(8,4),anchor='center',foreground=INK),
		'map':{'foreground':[('disabled',DISABLED)]},
		'layout':[('BeOS.button',{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})]},
		'TMenubutton': {'configure':dict(padding=(5,3),foreground=INK),
		'layout':[('BeOS.button',{'sticky':'nsew','children':[('Menubutton.padding',{'sticky':'nsew','children':[('Menubutton.indicator',{'side':'right','sticky':''}),('Menubutton.label',{'side':'left','sticky':'nsew'})]})]})]},
		'TEntry': {'configure':dict(padding=3,fieldbackground='#ffffff',foreground=INK,insertcolor=INK,selectbackground=BLUE,selectforeground='#ffffff'),
		'map':{'fieldbackground':[('disabled','#e4e4e4'),('readonly','#eeeeee')],'foreground':[('disabled',DISABLED)]},
		'layout':[('BeOS.field',{'sticky':'nsew','children':[('Entry.padding',{'sticky':'nsew','children':[('Entry.textarea',{'sticky':'nsew'})]})]})]},
		'TCombobox': {'configure':dict(padding=3,fieldbackground='#ffffff',foreground=INK,selectbackground=BLUE,selectforeground='#ffffff',arrowsize=17),
		'map':{'fieldbackground':[('disabled','#e4e4e4'),('readonly','#eeeeee')],'foreground':[('disabled',DISABLED),('readonly',INK)],'selectbackground':[('readonly','#eeeeee')],'selectforeground':[('readonly',INK)]},
		'layout':[('BeOS.field',{'sticky':'nsew','children':[('BeOS.combo.button',{'side':'right','sticky':'ns','children':[('BeOS.combo.downarrow',{'sticky':''})]}),('Combobox.padding',{'sticky':'nsew','children':[('Combobox.textarea',{'sticky':'nsew'})]})]})]},
		'TSpinbox': {'configure':dict(padding=3,fieldbackground='#ffffff',foreground=INK,arrowsize=12),
		'layout':[('BeOS.field',{'sticky':'nsew','children':[('Spinbox.arrows',{'side':'right','sticky':'ns','children':[('BeOS.spin.uparrow',{'side':'top','sticky':'ew'}),('BeOS.spin.downarrow',{'side':'bottom','sticky':'ew'})]}),('Spinbox.padding',{'sticky':'nsew','children':[('Spinbox.textarea',{'sticky':'nsew'})]})]})]},
		'TNotebook': {'configure':dict(background=PANEL,borderwidth=1,tabmargins=(3,3,3,0))},
		'TNotebook.Tab': {'configure':dict(padding=(8,4),background=PANEL,foreground=INK),
		'map':{'foreground':[('disabled',DISABLED)],'expand':[('selected',(0,2,0,0))]},
		'layout':[('BeOS.tab',{'sticky':'nsew','children':[('Notebook.padding',{'sticky':'nsew','children':[('Notebook.label',{'sticky':'nsew'})]})]})]},
		'Treeview': {'configure':dict(background='#ffffff',fieldbackground='#ffffff',foreground=INK,borderwidth=1,relief='sunken'),
		'map':{'background':[('selected',BLUE)],'foreground':[('disabled',DISABLED),('selected','#ffffff')]}},
		'Treeview.Heading': {'configure':dict(background=PANEL,foreground=INK,padding=(4,3),relief='raised'),
		'map':{'background':[('active','#ededed'),('pressed','#bfbfbf')]},
		'layout':[('BeOS.button',{'sticky':'nsew','children':[('Treeheading.padding',{'sticky':'nsew','children':[('Treeheading.image',{'side':'right','sticky':''}),('Treeheading.text',{'sticky':'we'})]})]})]},
		'TSeparator': {'configure':dict(background='#999999')},
		'Horizontal.TProgressbar': {'configure':dict(background=BLUE,troughcolor='#bfbfbf',bordercolor='#888888',lightcolor='#6f9ac7',darkcolor='#1f4e7a')},
		'Vertical.TProgressbar': {'configure':dict(background=BLUE,troughcolor='#bfbfbf',bordercolor='#888888',lightcolor='#6f9ac7',darkcolor='#1f4e7a')},
	})
	for kind,indicator in (('TCheckbutton','check'),('TRadiobutton','radio')):
		prefix = 'Checkbutton' if kind=='TCheckbutton' else 'Radiobutton'
		settings[kind] = {'configure':dict(background=PANEL,foreground=INK,padding=(2,2)),
			'map':{'background':[('active',PANEL)],'foreground':[('disabled',DISABLED)]},
			'layout':[(prefix+'.padding',{'sticky':'nsew','children':[('BeOS.'+indicator,{'side':'left','sticky':''}),(prefix+'.label',{'side':'left','sticky':'nsew'})]})]}
	for orient in ('Horizontal','Vertical'):
		vertical = orient=='Vertical'
		settings[orient+'.TScrollbar'] = {'configure':dict(arrowsize=17,width=17,borderwidth=0,troughcolor='#bfbfbf'),
			'layout':[(orient+'.Scrollbar.trough',{'sticky':'nsew','children':[
			('BeOS.uparrow' if vertical else 'BeOS.leftarrow',{'side':'top' if vertical else 'left','sticky':''}),
			('BeOS.downarrow' if vertical else 'BeOS.rightarrow',{'side':'bottom' if vertical else 'right','sticky':''}),
			('BeOS.'+orient+'.thumb',{'sticky':'nsew','children':[('BeOS.'+orient+'.grip',{'sticky':''})]})]})]}
		settings[orient+'.TScale'] = {'configure':dict(background=PANEL,troughcolor='#bfbfbf'),
			'layout':[('BeOS.'+orient+'.track',{'sticky':'ew' if not vertical else 'ns','children':[
			('BeOS.'+orient+'.slider',{'side':'left' if not vertical else 'top','sticky':''})]})]}
	style.theme_create(THEME_NAME,parent='clam',settings=settings)
	# ttk keeps Tcl image names, so their Python handles must outlive all widgets.
	root.beos_theme_images = images
	# Portable layouts are shared with other bundled image themes. Artwork and
	# palettes remain separate; registration never switches the active theme.
	root.beos_theme_recipe = settings
	return THEME_NAME
