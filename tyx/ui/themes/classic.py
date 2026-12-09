"""Portable layout registration and original artwork for classic ttk themes."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, TYPE_CHECKING
from PIL import Image, ImageDraw, ImageTk
from tkinter import font
from tyx.ui.themes.beos import register_beos_theme

if TYPE_CHECKING:
	from tkinter import ttk


@dataclass(frozen=True)
class ClassicPalette:
	name: str
	panel: str
	field: str
	top: str
	bottom: str
	edge: str
	accent: str
	selection: str
	selection_ink: str='#ffffff'
	ink: str='#202020'
	disabled: str='#888888'
	radius: int=2
	photon: bool=False


def mix(first: str, second: str, amount: float) -> str:
	"""Blend two RGB theme colors.

	Parameters
	----------
	first : str
		First hexadecimal RGB color.
	second : str
		Second hexadecimal RGB color.
	amount : float
		Fraction contributed by the second color.

	Returns
	-------
	str
		Blended hexadecimal RGB color.
	"""
	return '#'+''.join(f'{round(a+(b-a)*amount):02x}' for a,b in zip(bytes.fromhex(first[1:]),bytes.fromhex(second[1:])))


def button(palette: ClassicPalette, size: tuple[int,int]=(25,25), state: str='normal') -> Image.Image:
	"""Draw a stretchable beveled button face.

	Parameters
	----------
	palette : ClassicPalette
		Colors and corner treatment.
	size : tuple of int, optional
		Artwork width and height in pixels.
	state : str, optional
		Normal, pressed, active, focus or disabled appearance.

	Returns
	-------
	PIL.Image.Image
		RGBA artwork with a uniform tileable center.
	"""
	image=Image.new('RGBA',size);draw=ImageDraw.Draw(image);w,h=size
	top,bottom=palette.top,palette.bottom
	if state=='pressed':top,bottom=bottom,top
	elif state in ('active','focus'):top,bottom=mix(top,'#ffffff',.3),mix(bottom,palette.accent,.12)
	elif state=='disabled':top=bottom=mix(palette.panel,'#ffffff',.12)
	center=mix(top,bottom,.5)
	# The center is uniform so ttk can tile it without repeated gradient stripes.
	draw.rounded_rectangle((0,0,w-1,h-1),radius=palette.radius,fill=center,outline=palette.accent if state=='focus' else palette.edge)
	for offset in range(1,4):
		inset=2 if offset<palette.radius else 1
		draw.line((inset,offset,w-inset-1,offset),fill=mix(top,center,offset/4))
		draw.line((inset,h-1-offset,w-inset-1,h-1-offset),fill=mix(bottom,center,offset/4))
	draw.line((2,1,w-3,1),fill=palette.edge if state=='pressed' else '#ffffff')
	draw.line((1,2,1,h-3),fill=palette.edge if state=='pressed' else '#f7f7f7')
	if state=='focus':draw.rounded_rectangle((1,1,w-2,h-2),radius=max(0,palette.radius-1),outline=palette.accent)
	return image


def field(palette: ClassicPalette, state: str='normal') -> Image.Image:
	"""Draw a sunken entry-field border.

	Parameters
	----------
	palette : ClassicPalette
		Field and border colors.
	state : str, optional
		Normal, disabled or focus appearance.

	Returns
	-------
	PIL.Image.Image
		RGBA nine-slice field artwork.
	"""
	image=Image.new('RGBA',(15,15),palette.panel if state=='disabled' else palette.field);draw=ImageDraw.Draw(image)
	draw.rectangle((0,0,14,14),outline=palette.accent if state=='focus' else palette.edge)
	draw.line((1,1,13,1),fill='#969696');draw.line((1,1,1,13),fill='#969696')
	draw.line((1,13,13,13),fill='#ffffff');draw.line((13,1,13,13),fill='#ffffff')
	return image


def indicator(palette: ClassicPalette, radio: bool=False, selected: bool=False, disabled: bool=False, alternate: bool=False) -> Image.Image:
	"""Draw check-box or radio-button selection artwork.

	Parameters
	----------
	palette : ClassicPalette
		Theme colors and selection mark style.
	radio : bool, optional
		Draw a radio indicator instead of a check box.
	selected : bool, optional
		Show the selection mark.
	disabled : bool, optional
		Use muted colors.
	alternate : bool, optional
		Show the indeterminate check-box mark.

	Returns
	-------
	PIL.Image.Image
		Transparent RGBA indicator artwork.
	"""
	image=Image.new('RGBA',(19,19));draw=ImageDraw.Draw(image)
	fill=palette.panel if disabled else palette.field;edge=palette.disabled if disabled else palette.edge
	mark=palette.disabled if disabled else palette.ink if palette.photon else palette.accent
	if radio:
		draw.ellipse((2,2,16,16),fill=fill,outline=edge)
		draw.arc((3,3,15,15),180,270,fill='#999999');draw.arc((3,3,15,15),0,90,fill='#ffffff')
		if selected:draw.ellipse((6,6,12,12),fill=mark)
	else:
		draw.rounded_rectangle((2,2,16,16),radius=0 if palette.photon else 2,fill=fill,outline=edge)
		draw.line((3,3,15,3),fill='#b0b0b0');draw.line((3,3,3,15),fill='#b0b0b0')
		if alternate:draw.rectangle((6,8,12,10),fill=mark)
		elif selected:
			if palette.photon:draw.line((6,6,12,12),fill=mark,width=2);draw.line((12,6,6,12),fill=mark,width=2)
			else:draw.line((5,9,8,12,14,5),fill=mark,width=2)
	return image


def tab(palette: ClassicPalette, selected: bool=False, active: bool=False, disabled: bool=False) -> Image.Image:
	"""Draw a capped notebook tab.

	Parameters
	----------
	palette : ClassicPalette
		Tab colors and classic theme treatment.
	selected : bool, optional
		Blend the lower edge into the notebook panel.
	active : bool, optional
		Highlight a hovered tab.
	disabled : bool, optional
		Use the disabled edge accent.

	Returns
	-------
	PIL.Image.Image
		RGBA tab artwork with transparent corners.
	"""
	image=Image.new('RGBA',(31,23));draw=ImageDraw.Draw(image)
	fill=palette.panel if selected else mix(palette.panel,'#888888',.18)
	if active:fill=mix(fill,'#ffffff',.25)
	draw.polygon([(0,22),(0,4),(3,0),(27,0),(30,4),(30,22)],fill=fill,outline=palette.edge)
	draw.line((2,5,2,21),fill='#ffffff')
	if selected:
		draw.line((4,1,26,1),fill=palette.edge if palette.photon else palette.accent,width=2)
		draw.line((1,22,29,22),fill=palette.panel)
	elif disabled:draw.line((4,1,26,1),fill=palette.disabled)
	return image


def arrow(palette: ClassicPalette, direction: str, size: tuple[int,int]=(17,17), state: str='normal', face: bool=True) -> Image.Image:
	"""Draw a direction arrow with an optional button face.

	Parameters
	----------
	palette : ClassicPalette
		Theme colors.
	direction : str
		Up, down, left or right direction.
	size : tuple of int, optional
		Artwork width and height in pixels.
	state : str, optional
		Button appearance state.
	face : bool, optional
		Include a beveled button background.

	Returns
	-------
	PIL.Image.Image
		RGBA arrow artwork.
	"""
	image=button(palette,size,state) if face else Image.new('RGBA',size);draw=ImageDraw.Draw(image);x,y=size[0]//2,size[1]//2
	points={'up':[(x-4,y+2),(x,y-2),(x+4,y+2)],'down':[(x-4,y-2),(x,y+2),(x+4,y-2)],'left':[(x+2,y-4),(x-2,y),(x+2,y+4)],'right':[(x-2,y-4),(x+2,y),(x-2,y+4)]}[direction]
	draw.polygon(points,fill=palette.disabled if state=='disabled' else palette.ink)
	return image


def renamed(value: Any, prefix: str) -> Any:
	"""Give portable image-element references a theme-specific prefix.

	Parameters
	----------
	value : object
		Style recipe value, sequence or nested mapping.
	prefix : str
		Theme namespace replacing the shared layout prefix.

	Returns
	-------
	object
		Independent recipe values with renamed element references.
	"""
	if isinstance(value,str):return value.replace('BeOS.',prefix+'.')
	if isinstance(value,dict):return {key:renamed(item,prefix) for key,item in value.items()}
	if isinstance(value,(tuple,list)):return type(value)(renamed(item,prefix) for item in value)
	return value


def register_classic_theme(style: ttk.Style, palette: ClassicPalette) -> str:
	"""Register palette-specific artwork using the shared portable ttk layouts.

	Parameters
	----------
	style : tkinter.ttk.Style
		Style registry in the owning Tcl interpreter.
	palette : ClassicPalette
		Original artwork parameters and colors for this classic theme.

	Returns
	-------
	str
		Registered theme name; registration leaves theme selection unchanged.
	"""
	if palette.name in style.theme_names():return palette.name
	register_beos_theme(style);root=style.master;images={}
	settings={name:renamed(recipe,palette.name) for name,recipe in root.beos_theme_recipe.items() if 'element create' not in recipe}
	def element(name: str, base: Image.Image, states: tuple[tuple[str,Image.Image],...]=(), border: int | tuple[int,...]=3, sticky: str='nsew') -> None:
		"""Define a themed ttk element and its associated image resources.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		base : Image.Image
			Base used by this operation.
		states : tuple[tuple[str, Image.Image], ...], optional
			States used by this operation.
		border : int | tuple[int, ...], optional
			Border used by this operation.
		sticky : str, optional
			Sticky used by this operation.
		"""
		def photo(key: str, art: Image.Image) -> ImageTk.PhotoImage:
			"""Return the photo for the element.

			Parameters
			----------
			key : str
				Key identifying the requested item or cached result.
			art : Image.Image
				Art used by this operation.

			Returns
			-------
			ImageTk.PhotoImage
				The photo for the element.
			"""
			images[key]=ImageTk.PhotoImage(art,master=root);return images[key]
		spec=['image',photo(name,base)]
		for number,(state,art) in enumerate(states):spec.append((*state.split(),photo(name+str(number),art)))
		spec.append(dict(border=border,sticky=sticky));settings[palette.name+'.'+name]={'element create':tuple(spec)}
	def buttons(name: str, size: tuple[int,int]=(25,25)) -> None:
		"""Define themed ttk button elements and their image resources.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		size : tuple[int, int], optional
			Requested size of the value or rendered resource.
		"""
		element(name,button(palette,size),tuple((state,button(palette,size,state)) for state in ('disabled','pressed','active','focus')))
	buttons('button');buttons('combo.button',(17,17))
	element('combo.downarrow',arrow(palette,'down',face=False),(('disabled',arrow(palette,'down',state='disabled',face=False)),),border=0,sticky='')
	element('field',field(palette),tuple((state,field(palette,state)) for state in ('disabled','focus')),border=2)
	element('tab',tab(palette),(('disabled',tab(palette,disabled=True)),('selected',tab(palette,selected=True)),('active',tab(palette,active=True))),border=(5,5,5,2))
	for name,radio in (('check',False),('radio',True)):
		element(name,indicator(palette,radio),(('disabled selected',indicator(palette,radio,True,True)),('disabled',indicator(palette,radio,disabled=True)),('selected',indicator(palette,radio,True)),('alternate',indicator(palette,radio,alternate=True))),border=0,sticky='')
	for direction in ('up','down','left','right'):
		element(direction+'arrow',arrow(palette,direction),tuple((state,arrow(palette,direction,state=state)) for state in ('disabled','pressed','active')))
	for direction in ('up','down'):
		element('spin.'+direction+'arrow',arrow(palette,direction,(17,11)),tuple((state,arrow(palette,direction,(17,11),state)) for state in ('disabled','pressed')))
	for orient in ('Horizontal','Vertical'):
		vertical=orient=='Vertical';buttons(orient+'.thumb',(17,17));buttons(orient+'.slider',(23,17) if vertical else (17,23))
		grip=Image.new('RGBA',(17,17));draw=ImageDraw.Draw(grip)
		for offset in (5,8,11):
			line=(4,offset,12,offset) if vertical else (offset,4,offset,12)
			draw.line(line,fill=palette.edge)
		element(orient+'.grip',grip,border=0,sticky='')
		track=Image.new('RGBA',(7,17) if vertical else (17,7),mix(palette.panel,'#888888',.3))
		element(orient+'.track',track,border=2,sticky='ns' if vertical else 'ew')
	settings['.']['configure'].update(background=palette.panel,foreground=palette.ink,bordercolor=palette.edge,lightcolor='#ffffff',darkcolor=palette.edge,troughcolor=mix(palette.panel,'#888888',.3),selectbackground=palette.selection,selectforeground=palette.selection_ink)
	settings['.']['map']={'foreground':[('disabled',palette.disabled)]}
	for name in ('TFrame','TLabel','TLabelframe','TLabelframe.Label','TCheckbutton','TRadiobutton','TNotebook','TNotebook.Tab'):
		settings[name]['configure'].update(background=palette.panel,foreground=palette.ink)
		settings[name]['map']={'background':[('active',palette.panel)],'foreground':[('disabled',palette.disabled)]}
	for name in ('TButton','TMenubutton','Treeview.Heading'):
		settings[name]['configure'].update(background=palette.panel,foreground=palette.ink)
		settings[name]['map']={'foreground':[('disabled',palette.disabled)]}
	for name in ('TEntry','TCombobox','TSpinbox'):
		settings[name]['configure'].update(fieldbackground=palette.field,foreground=palette.ink,selectbackground=palette.selection,selectforeground=palette.selection_ink)
		settings[name]['map']={'fieldbackground':[('disabled',palette.panel),('readonly',palette.field)],'foreground':[('disabled',palette.disabled),('readonly',palette.ink)],'selectbackground':[('readonly','!focus',palette.field),('focus',palette.selection)],'selectforeground':[('readonly','!focus',palette.ink),('focus',palette.selection_ink)]}
	settings['Treeview']['configure'].update(background=palette.field,fieldbackground=palette.field,foreground=palette.ink,rowheight=max(22,font.nametofont('TkDefaultFont',root=root).metrics('linespace')+6))
	settings['Treeview']['map']={'background':[('selected',palette.selection)],'foreground':[('disabled',palette.disabled),('selected',palette.selection_ink)]}
	for orient in ('Horizontal','Vertical'):
		settings[orient+'.TScrollbar']['configure'].update(troughcolor=mix(palette.panel,'#888888',.3))
		settings[orient+'.TScale']['configure'].update(background=palette.panel,troughcolor=mix(palette.panel,'#888888',.3))
		settings[orient+'.TProgressbar']['configure'].update(background=palette.accent,troughcolor=palette.field,bordercolor=palette.edge,lightcolor=mix(palette.accent,'#ffffff',.35),darkcolor=palette.edge)
	style.theme_create(palette.name,parent='clam',settings=settings)
	if not hasattr(root,'classic_theme_images'):root.classic_theme_images={}
	root.classic_theme_images[palette.name]=images
	return palette.name
