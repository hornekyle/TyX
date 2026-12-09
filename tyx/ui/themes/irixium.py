"""Original Tk artwork inspired by phob1an's Irixium Kvantum theme.

Reference: https://www.opencode.net/phob1an/irixium (Kvantum/Irixium).
Shares portable ttk layout primitives with BeOS; no Qt, Kvantum or KDE
runtime. No upstream SVGs, fonts or other artwork are distributed with this
implementation.
"""
from __future__ import annotations
from typing import Sequence, TYPE_CHECKING

if TYPE_CHECKING:
	from tkinter import ttk


from PIL import Image,ImageDraw,ImageTk
from tkinter import font
from tyx.ui.themes.beos import register_beos_theme

THEME_NAME='Irixium'
PANEL='#c1c1c1';INK='#000000';FIELD='#9ebfbf';SELECT='#e3e3e3';DISABLED='#808080'
TAB_BORDER=(9,9,9,3)


def bevel(size: tuple[int, int]=(25,25),pressed: bool=False,active: bool=False,disabled: bool=False) -> Image.Image:
	"""Return the bevel for the irixium.

	Parameters
	----------
	size : tuple[int, int], optional
		Requested size of the value or rendered resource.
	pressed : bool, optional
		Whether to enable pressed for this operation.
	active : bool, optional
		Whether to enable active for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.

	Returns
	-------
	Image.Image
		The bevel for the irixium.
	"""
	fill='#b1b1b1' if disabled else '#c5c5c5' if pressed else '#b5b5b5' if active else '#999999'
	image=Image.new('RGBA',size,fill);draw=ImageDraw.Draw(image);w,h=size
	light,dark=('#606060','#f7f7f7') if pressed else ('#f7f7f7','#555555')
	draw.rectangle((0,0,w-1,h-1),outline='#555555')
	for i,color in ((1,light),(2,'#a0a0a0' if pressed else '#dedede')):
		draw.line((i,i,w-i-1,i),fill=color);draw.line((i,i,i,h-i-1),fill=color)
	draw.line((1,h-2,w-2,h-2),fill=dark);draw.line((w-2,1,w-2,h-2),fill=dark)
	return image


def field(focus: bool=False,disabled: bool=False) -> Image.Image:
	"""Return the field for the irixium.

	Parameters
	----------
	focus : bool, optional
		Whether to enable focus for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.

	Returns
	-------
	Image.Image
		The field for the irixium.
	"""
	image=Image.new('RGBA',(15,15),PANEL if disabled else '#a9caca' if focus else FIELD)
	draw=ImageDraw.Draw(image);draw.rectangle((0,0,14,14),outline='#555555')
	draw.line((1,1,13,1),fill='#777777');draw.line((1,1,1,13),fill='#777777')
	draw.line((1,13,13,13),fill='#f7f7f7');draw.line((13,1,13,13),fill='#f7f7f7')
	return image


def indicator(radio: bool=False,selected: bool=False,disabled: bool=False,alternate: bool=False) -> Image.Image:
	"""Return the indicator for the irixium.

	Parameters
	----------
	radio : bool, optional
		Whether to enable radio for this operation.
	selected : bool, optional
		Items or identifiers selected for the operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.
	alternate : bool, optional
		Whether to enable alternate for this operation.

	Returns
	-------
	Image.Image
		The indicator for the irixium.
	"""
	image=Image.new('RGBA',(19,19));draw=ImageDraw.Draw(image)
	if radio:
		points=[(9,1),(17,9),(9,17),(1,9)]
		draw.polygon(points,fill='#b5b5b5',outline='#555555')
		draw.line((2,9,9,2,16,9),fill='#f7f7f7',width=2)
		if selected:draw.polygon([(9,4),(14,9),(9,14)],fill=DISABLED if disabled else '#ffff55')
	else:
		image.alpha_composite(bevel((17,17),pressed=selected,disabled=disabled),(1,1))
		if selected:draw.line((4,9,7,12,14,5),fill=DISABLED if disabled else '#d60000',width=2)
		elif alternate:draw.rectangle((5,8,13,10),fill=DISABLED if disabled else '#d60000')
	return image


def arrow(direction: str,disabled: bool=False,size: tuple[int, int]=(17,17),button: bool=False,pressed: bool=False) -> Image.Image:
	"""Return the arrow for the irixium.

	Parameters
	----------
	direction : str
		Direction of traversal, movement or replay.
	disabled : bool, optional
		Whether to enable disabled for this operation.
	size : tuple[int, int], optional
		Requested size of the value or rendered resource.
	button : bool, optional
		Button widget or button identifier receiving the action.
	pressed : bool, optional
		Whether to enable pressed for this operation.

	Returns
	-------
	Image.Image
		The arrow for the irixium.
	"""
	image=bevel(size,pressed=pressed,disabled=disabled) if button else Image.new('RGBA',size)
	draw=ImageDraw.Draw(image);x,y=size[0]//2,size[1]//2
	points={'up':[(x-4,y+2),(x,y-3),(x+4,y+2)],'down':[(x-4,y-2),(x,y+3),(x+4,y-2)],'left':[(x+2,y-4),(x-3,y),(x+2,y+4)],'right':[(x-2,y-4),(x+3,y),(x-2,y+4)]}[direction]
	draw.polygon(points,fill=DISABLED if disabled else '#555555')
	return image


def tab(selected: bool=False,active: bool=False,disabled: bool=False) -> Image.Image:
	# Only a uniform one-pixel row may tile vertically. Keep the sloped cap
	# entirely inside the fixed top border, even with multiline/large labels.
	"""Return the tab for the irixium.

	Parameters
	----------
	selected : bool, optional
		Items or identifiers selected for the operation.
	active : bool, optional
		Whether to enable active for this operation.
	disabled : bool, optional
		Whether to enable disabled for this operation.

	Returns
	-------
	Image.Image
		The tab for the irixium.
	"""
	image=Image.new('RGBA',(31,13));draw=ImageDraw.Draw(image)
	fill=PANEL if selected else '#b5b5b5' if active else '#a6a6a6'
	points=[(0,12),(0,8),(7,0),(23,0),(30,8),(30,12)]
	draw.polygon(points,fill=fill,outline='#555555')
	draw.line((1,11,1,8,8,1,22,1),fill='#f7f7f7',width=1)
	draw.line((23,1,29,8,29,11),fill='#606060')
	if selected:draw.line((1,12,29,12),fill=PANEL)
	return image


def register_irixium_theme(style: ttk.Style) -> str:
	"""Register once per interpreter without changing the user's active theme.

	Parameters
	----------
	style : tkinter.ttk.Style
		Style associated with the application's Tcl interpreter.

	Returns
	-------
	str
		Registered theme name, suitable for ``Style.theme_use``.
	"""
	if THEME_NAME in style.theme_names():return THEME_NAME
	register_beos_theme(style)
	root=style.master;images={}
	def rename(value: str) -> str:
		"""Rename the register irixium theme.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if isinstance(value,str):return value.replace('BeOS.','Irixium.')
		if isinstance(value,dict):return {k:rename(v) for k,v in value.items()}
		if isinstance(value,(tuple,list)):return type(value)(rename(v) for v in value)
		return value
	settings={name:rename(recipe) for name,recipe in root.beos_theme_recipe.items() if 'element create' not in recipe}
	def element(name: str,image: Image.Image,states: Sequence[tuple[str, Image.Image]]=(),border: int | tuple[int, ...]=3,sticky: str='nsew') -> None:
		"""Define a themed ttk element and its associated image resources.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		image : Image.Image
			Image data or Tk image resource to display.
		states : Sequence[tuple[str, Image.Image]], optional
			States used by this operation.
		border : int | tuple[int, ...], optional
			Border used by this operation.
		sticky : str, optional
			Sticky used by this operation.
		"""
		def photo(key: str,value: Image.Image) -> ImageTk.PhotoImage:
			"""Return the photo for the element.

			Parameters
			----------
			key : str
				Key identifying the requested item or cached result.
			value : Image.Image
				Value to validate, assign or convert.

			Returns
			-------
			ImageTk.PhotoImage
				The photo for the element.
			"""
			images[key]=ImageTk.PhotoImage(value,master=root);return images[key]
		spec=['image',photo(name,image)]
		for i,(state,art) in enumerate(states):spec.append((*state.split(),photo(name+str(i),art)))
		spec.append(dict(border=border,sticky=sticky));settings['Irixium.'+name]={'element create':tuple(spec)}
	def buttons(name: str,size: tuple[int, int]=(25,25)) -> None:
		"""Define themed ttk button elements and their image resources.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.
		size : tuple[int, int], optional
			Requested size of the value or rendered resource.
		"""
		element(name,bevel(size),[('disabled',bevel(size,disabled=True)),('pressed',bevel(size,pressed=True)),('active',bevel(size,active=True)),('focus',bevel(size,active=True))])
	buttons('button');buttons('combo.button',(17,17))
	element('combo.downarrow',arrow('down'),[('disabled',arrow('down',disabled=True))],border=0,sticky='')
	element('field',field(),[('disabled',field(disabled=True)),('focus',field(focus=True))],border=2)
	element('tab',tab(),[('disabled',tab(disabled=True)),('selected',tab(selected=True)),('active',tab(active=True))],border=TAB_BORDER)
	for name,radio in (('check',False),('radio',True)):
		element(name,indicator(radio),[('disabled selected',indicator(radio,True,True)),('disabled',indicator(radio,disabled=True)),('selected',indicator(radio,True)),('alternate',indicator(radio,alternate=True))],border=0,sticky='')
	for direction in ('up','down','left','right'):
		element(direction+'arrow',arrow(direction,button=True),[('disabled',arrow(direction,disabled=True,button=True)),('pressed',arrow(direction,button=True,pressed=True))])
	for direction in ('up','down'):
		element('spin.'+direction+'arrow',arrow(direction,button=True,size=(17,11)),[('disabled',arrow(direction,disabled=True,button=True,size=(17,11))),('pressed',arrow(direction,button=True,pressed=True,size=(17,11)))])
	for orient in ('Horizontal','Vertical'):
		vertical=orient=='Vertical';buttons(orient+'.thumb',(17,17));buttons(orient+'.slider',(23,17) if vertical else (17,23))
		grip=Image.new('RGBA',(17,17));draw=ImageDraw.Draw(grip)
		for offset in (6,9,12):
			if vertical:draw.line((5,offset,11,offset),fill='#555555');draw.line((5,offset+1,11,offset+1),fill='#dedede')
			else:draw.line((offset,5,offset,11),fill='#555555');draw.line((offset+1,5,offset+1,11),fill='#dedede')
		element(orient+'.grip',grip,border=0,sticky='')
		track=Image.new('RGBA',(7,17) if vertical else (17,7),'#808080')
		element(orient+'.track',track,border=2,sticky='ns' if vertical else 'ew')
	settings['.']['configure'].update(background=PANEL,foreground=INK,bordercolor='#555555',lightcolor='#f7f7f7',darkcolor='#606060',troughcolor='#808080',selectbackground=SELECT,selectforeground=INK)
	settings['.']['map']={'foreground':[('disabled',DISABLED)]}
	for name in ('TFrame','TLabel','TLabelframe','TLabelframe.Label','TCheckbutton','TRadiobutton','TNotebook','TNotebook.Tab'):
		settings[name]['configure'].update(background=PANEL,foreground=INK)
		if 'map' in settings[name]:
			settings[name]['map']['foreground']=[('disabled',DISABLED)]
			if 'background' in settings[name]['map']:settings[name]['map']['background']=[('active',PANEL)]
	for name in ('TButton','TMenubutton','Treeview.Heading'):
		settings[name]['configure'].update(background='#999999',foreground=INK)
		settings[name]['map']={'foreground':[('disabled',DISABLED)]}
	for name in ('TEntry','TCombobox','TSpinbox'):
		settings[name]['configure'].update(fieldbackground=FIELD,foreground=INK,selectbackground=SELECT,selectforeground=INK)
		settings[name]['map']={'fieldbackground':[('disabled',PANEL),('readonly',FIELD)],'foreground':[('disabled',DISABLED),('readonly',INK)],'selectbackground':[('readonly',FIELD)],'selectforeground':[('readonly',INK)]}
	settings['Treeview']['configure'].update(background=FIELD,fieldbackground=FIELD,foreground=INK,rowheight=max(22,font.nametofont('TkDefaultFont',root=root).metrics('linespace')+6))
	settings['Treeview']['map']={'background':[('selected',SELECT)],'foreground':[('disabled',DISABLED),('selected',INK)]}
	for orient in ('Horizontal','Vertical'):
		settings[orient+'.TScrollbar']['configure'].update(troughcolor='#808080')
		settings[orient+'.TScale']['configure'].update(background=PANEL,troughcolor='#808080')
		settings[orient+'.TProgressbar']['configure'].update(background='#688686',troughcolor='#808080',bordercolor='#555555',lightcolor='#afc6c6',darkcolor='#555555')
	style.theme_create(THEME_NAME,parent='clam',settings=settings)
	root.irixium_theme_images=images
	return THEME_NAME
