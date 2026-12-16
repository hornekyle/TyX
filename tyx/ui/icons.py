"""Shared, text-labeled dialog buttons with small antialiased action icons."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.app


import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw
from tyx.ui.chrome_icons import static_photo


def action_for(text: str) -> str:
	"""Return the action for for the icons.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.

	Returns
	-------
	str
		The action for for the icons.
	"""
	value=text.lower().strip(' .…←→')
	for words,action in (
		(('cut',), 'cut'), (('copy',), 'copy'), (('paste',), 'paste'),
		(('undo',), 'undo'), (('redo',), 'redo'), (('edit',), 'edit'),
		(('delete','remove'), 'cancel'), (('jump','definition'), 'reference'),
		(('cancel','close','no','discard','stop'), 'cancel'),
		(('restore','default','reset'), 'reset'),
		(('choose','color'), 'color'),
		(('browse','open','folder','contents'), 'open'),
		(('save',), 'save'), (('back','previous'), 'back'), (('forward','next'), 'forward'),
		(('reference','label'), 'reference'), (('find',), 'find'), (('replace',), 'replace'),
		(('uncheck',), 'unchecked'), (('check',), 'checked'),
		(('apply','ok','yes','set','select','go'), 'accept')):
		if any(word in value for word in words):return action
	return 'accept'


def button_image(master: ttk.Frame|tyx.ui.app.Application, action: str) -> tk.PhotoImage:
	"""Return the button image for the icons.

	Parameters
	----------
	master : ttk.Frame | tyx.ui.app.Application
		Parent Tk widget in the same Tcl interpreter.
	action : str
		Action identifier or callback to dispatch.

	Returns
	-------
	tkinter.PhotoImage
		The button image for the icons.
	"""
	root=master._root()
	if not hasattr(root,'dialog_button_images'):
		root.dialog_button_images={}
		def clear(event: tk.Event) -> None:
			"""Clear the button image.

			Parameters
			----------
			event : tk.Event
				Event that triggered this handler; omitted for a direct call.
			"""
			if event.widget is root:root.dialog_button_images.clear()
		root.bind('<Destroy>',clear,add=True)
	if action in root.dialog_button_images:return root.dialog_button_images[action]
	photo=static_photo(root,'button',action,draw_button_icon)
	root.dialog_button_images[action]=photo
	return photo


BUTTON_ACTIONS = ('cut','copy','paste','undo','redo','edit','accept','cancel','reset','open','save','back','forward','color','find','replace','reference','unchecked','checked','delete')


def draw_button_icon(action: str) -> Image.Image:
	"""Rasterize an original dialog-button icon for generation or fallback."""
	image=Image.new('RGBA',(80,80));d=ImageDraw.Draw(image)
	ink='#284a63';green='#438b4b';blue='#80b2d2';red='#bc4942'
	if action=='cut':
		d.ellipse((7,45,29,67),outline=ink,width=5);d.ellipse((45,45,67,67),outline=ink,width=5)
		d.line((23,49,59,10),fill=ink,width=5);d.line((51,49,15,10),fill=ink,width=5)
	elif action in ('copy','paste'):
		if action=='copy':d.rectangle((12,9,49,55),fill=blue,outline=ink,width=4)
		else:
			d.rounded_rectangle((10,12,61,67),radius=4,fill='#e8bb59',outline=ink,width=4)
			d.rectangle((23,7,48,20),fill=blue,outline=ink,width=3)
		d.rectangle((29,27,67,72),fill='white',outline=ink,width=4)
		for y in (39,49,59):d.line((37,y,58,y),fill=ink,width=3)
	elif action in ('undo','redo'):
		start,end=(195,520) if action=='undo' else (20,345)
		d.arc((16,22,64,66),start,end,fill=ink,width=7)
		points=[(6,31),(30,9),(31,39)]
		if action=='redo':
			points=[(80-x,y) for x,y in points]
		d.polygon(points,fill=blue,outline=ink,width=3)
	elif action=='edit':
		d.polygon([(14,65),(20,43),(55,8),(70,23),(35,58)],fill='#e8bb59',outline=ink,width=4)
		d.polygon([(14,65),(20,43),(35,58)],fill=ink)
	elif action=='accept':d.line([(12,39),(31,59),(68,18)],fill=green,width=12,joint='curve')
	elif action=='cancel':
		d.line((19,19,61,61),fill=red,width=11);d.line((61,19,19,61),fill=red,width=11)
	elif action=='reset':
		d.arc((15,15,65,65),35,315,fill=green,width=9);d.polygon([(5,16),(30,13),(18,38)],fill=green)
	elif action=='open':
		d.polygon([(8,22),(30,22),(38,30),(70,30),(70,64),(8,64)],fill='#e8bb59',outline=ink,width=4)
		d.polygon([(8,64),(18,36),(75,36),(65,64)],fill='#f7d77d',outline=ink,width=4)
	elif action=='save':
		d.polygon([(13,10),(57,10),(69,22),(69,70),(13,70)],fill=blue,outline=ink,width=4)
		d.rectangle((25,10,53,31),fill='white',outline=ink,width=3);d.rectangle((25,45,57,70),fill='white',outline=ink,width=3)
	elif action in ('back','forward'):
		points=[(9,40),(36,14),(36,29),(69,29),(69,51),(36,51),(36,66)]
		if action=='forward':points=[(80-x,y) for x,y in points]
		d.polygon(points,fill=blue,outline=ink,width=4)
	elif action=='color':
		for x,y,c in [(10,10,'#cc4444'),(40,10,'#e8bb59'),(10,40,'#438b4b'),(40,40,'#447cbb')]:d.rectangle((x,y,x+29,y+29),fill=c,outline=ink,width=3)
	elif action in ('find','replace'):
		d.ellipse((10,8,51,49),fill='#e6f2fa',outline=ink,width=6);d.line((47,45,70,69),fill=ink,width=10)
		if action=='replace':d.line([(16,32),(39,32),(33,25)],fill=green,width=5)
	elif action=='reference':
		d.rounded_rectangle((7,33,48,61),radius=12,outline=ink,width=6);d.rounded_rectangle((33,17,74,45),radius=12,outline=ink,width=6)
	else:
		d.rectangle((13,13,67,67),fill='white',outline=ink,width=5)
		if action=='checked':d.line([(22,38),(35,51),(59,24)],fill=green,width=8)
	return image.resize((16,16),Image.Resampling.LANCZOS)


class IconButton(ttk.Button):
	"""Preserve supplied icons or infer one from the action label.

	Keep explicitly supplied icons; otherwise infer an icon from the action
	label.

	Parameters
	----------
	master : tkinter.Misc, optional
		Parent widget in the same Tcl interpreter.
	**options : dict, optional
		Tk construction/configuration options forwarded to the underlying
		widget.
	"""
	def __init__(self,master: tk.Misc | None=None,**options: Any) -> None:
		"""Initialize the icon button.

		Parameters
		----------
		master : tk.Misc | None, optional
			Parent Tk widget in the same Tcl interpreter.
		**options : dict, optional
			Additional keyword options supplied to the underlying operation.
		"""
		action=options.pop('icon_action',None) or action_for(options.get('text',''))
		self.button_photo = options.get('image')
		if not options.get('image'):
			self.button_photo=button_image(master,action)
			options['image']=self.button_photo
		options.setdefault('compound','left')
		options.setdefault('width',0)
		super().__init__(master,**options)

	def destroy(self) -> None:
		"""Destroy the icon button and release its resources."""
		self.button_photo=None
		super().destroy()
