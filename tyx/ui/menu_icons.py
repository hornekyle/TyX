"""Distinct action artwork shared by local menus and desktop menu export."""
from __future__ import annotations
from collections import OrderedDict
from functools import lru_cache
from io import BytesIO
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk
from tyx.ui.icons import action_for

# Base artwork plus a semantic badge keeps related actions recognizable.
ACTIONS = {
	'new':('document','+'), 'new archive project':('archive','+'),
	'open':('folder','>'), 'open recent':('folder','clock'),
	'import lyx':('document','L'), 'review disk version':('document','?'),
	'reload from disk':('document','reload'), 'save':('save',''),
	'save as':('save','pen'), 'save all':('save','stack'),
	'close tab':('tab','x'), 'exit':('door','>'),
	'undo':('undo',''), 'redo':('redo',''), 'cut':('cut',''),
	'copy':('copy',''), 'paste':('paste',''), 'select all':('select',''),
	'find and replace':('find','arrows'), 'preferences':('gear',''),
	'display equation':('equation','display'), 'inline equation':('equation','inline'),
	'heading':('heading',''), 'figure object':('figure',''), 'table':('table',''),
	'reference':('link',''), 'inline commands':('code','+'),
	'no inline commands configured':('code','-'), 'source view':('code',''),
	'split horizontally':('split','horizontal'), 'split vertically':('split','vertical'),
	'show toolbar':('toolbar',''), 'lock toolbar location':('toolbar','L'), 'float toolbar':('toolbar','up'), 'refresh equation images':('equation','reload'),
	'document statistics':('chart',''), 'reading level':('book','A'),
	'panels':('panels',''), 'show references':('link','panel'),
	'show document outline':('outline',''), 'show build output':('terminal',''),
	'show find and replace':('find','panel'), 'show archive contents':('archive','panel'),
	'build document':('play','document'), 'stop build':('stop',''),
	'build archive with python-typst':('archive','play'), 'configuration':('sliders',''),
	'instructions':('book','?'), 'install':('computer','down'), 'uninstall':('computer','x'), 'about':('info',''),
	'no recent files':('folder','-'), 'clear recent files':('folder','x'),
	'new project':('archive','new'), 'open project':('archive','>'), 'save project':('archive','save'),
	'save project as':('archive','pen'), 'add files':('document','in'),
	'new file':('document','new'), 'new folder':('folder','+'),
	'delete':('trash',''), 'rename':('document','pen'), 'close project':('archive','x'),
	'float':('panels','up'), 'hide':('panels','-'),
	'dock left':('dock','left'), 'dock right':('dock','right'),
	'dock top':('dock','top'), 'dock bottom':('dock','bottom'),
	'delete selection':('select','x'), 'indent selection':('lines','>'),
	'unindent selection':('lines','<'), 'copy as reference':('link','copy'),
	'copy reference':('link','copy'), 'jump to definition':('link','>'),
	'ignore word for this session':('book','-'), 'add to personal dictionary':('book','+'),
	'no suggestions':('book','x'), 'edit equation':('equation','pen'),
	'edit figure':('figure','pen'), 'edit command':('code','pen'),
	'copy equation source':('equation','copy'), 'copy figure source':('figure','copy'),
	'copy command source':('code','copy'),
	'file':('folder',''), 'edit':('lines','pen'), 'insert':('code','in'),
	'view':('panels','eye'), 'build':('play',''), 'help':('book','i'),
}


def icon_key(label: str) -> tuple[str,str]:
	"""Resolve named actions and dynamic commands to semantic icon artwork.

	Parameters
	----------
	label : str
		Visible action label.

	Returns
	-------
	tuple of str and str
		Base drawing and distinguishing badge.
	"""
	key=label.casefold().strip(' .…')
	if key in ACTIONS:return ACTIONS[key]
	if label.startswith('#'):return 'code',label[1:3].upper()
	if label.startswith('Profile '):return 'gear',label[8:10].upper()
	if ' — ' in label:return 'document','clock'
	base=action_for(label)
	return (base,'') if base in ('cut','copy','paste','undo','redo') else ('document',label[:2].upper())


@lru_cache(maxsize=128)
def icon_png(label: str) -> bytes:
	"""Render bounded, cached PNG artwork for a menu action.

	Parameters
	----------
	label : str
		Action label, including dynamic command identifiers.

	Returns
	-------
	bytes
		Antialiased transparent 18-pixel PNG for local and global menus.
	"""
	base,badge=icon_key(label);image=Image.new('RGBA',(72,72));d=ImageDraw.Draw(image)
	ink='#284a63';blue='#82aec9';paper='#fff8e7';green='#438b4b';red='#bc4942'
	if base in ('document','archive','copy','paste'):
		if base=='copy':d.rectangle((7,7,43,53),fill=blue,outline=ink,width=3)
		if base=='paste':d.rectangle((6,6,53,60),fill='#e8bb59',outline=ink,width=3)
		d.polygon([(17,7),(47,7),(61,21),(61,65),(17,65)],fill=paper,outline=ink,width=3)
		d.line([(47,7),(47,21),(61,21)],fill=ink,width=3)
		if base=='archive':
			for y in range(27,59,8):d.rectangle((30,y,37,y+4),fill=blue);d.rectangle((38,y+3,45,y+7),fill=ink)
		else:
			for y in (31,41,51):d.line((25,y,51,y),fill=blue,width=3)
	elif base=='folder':
		d.polygon([(5,18),(27,18),(35,26),(64,26),(64,61),(5,61)],fill='#e8bb59',outline=ink,width=3)
		d.polygon([(5,61),(14,33),(69,33),(61,61)],fill='#f7d77d',outline=ink,width=3)
	elif base=='save':
		d.polygon([(9,7),(53,7),(65,19),(65,65),(9,65)],fill=blue,outline=ink,width=3)
		d.rectangle((21,7,49,28),fill=paper,outline=ink,width=3);d.rectangle((20,43,53,65),fill=paper,outline=ink,width=3)
	elif base=='tab':
		d.rectangle((6,16,66,60),fill=paper,outline=ink,width=3);d.rectangle((8,11,39,27),fill=blue,outline=ink,width=3)
	elif base=='door':
		d.rectangle((12,7,48,65),fill=paper,outline=ink,width=3);d.polygon([(16,11),(40,19),(40,62),(16,65)],fill=blue,outline=ink,width=3)
	elif base in ('undo','redo'):
		d.arc((12,17,62,62),20,300,fill=ink,width=7)
		d.polygon([(4,23),(27,9),(24,38)],fill=blue,outline=ink,width=2)
		if base=='redo':image=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT);d=ImageDraw.Draw(image)
	elif base=='cut':
		d.ellipse((8,43,28,63),outline=ink,width=4);d.ellipse((41,43,61,63),outline=ink,width=4)
		d.line((22,47,54,9),fill=ink,width=4);d.line((46,47,16,9),fill=ink,width=4)
	elif base=='select':
		for x in (8,24,40,56):d.line((x,8,x+8,8),fill=ink,width=3);d.line((x,64,x+8,64),fill=ink,width=3)
		for y in (8,24,40,56):d.line((8,y,8,y+8),fill=ink,width=3);d.line((64,y,64,y+8),fill=ink,width=3)
		d.rectangle((20,24,52,48),fill=blue)
	elif base=='find':
		d.ellipse((7,7,48,48),fill='#d9e9f0',outline=ink,width=5);d.line((44,44,65,65),fill=ink,width=8)
	elif base in ('gear','sliders'):
		if base=='gear':
			for angle in range(0,360,45):d.arc((9,9,63,63),angle,angle+26,fill=ink,width=10)
			d.ellipse((19,19,53,53),fill=blue,outline=ink,width=4);d.ellipse((29,29,43,43),fill=paper,outline=ink,width=3)
		else:
			for x,y in ((16,26),(36,47),(56,19)):d.line((x,7,x,65),fill=ink,width=3);d.rectangle((x-6,y-6,x+6,y+6),fill=blue,outline=ink,width=3)
	elif base=='equation':
		d.line([(50,15),(23,15),(39,35),(23,57),(50,57)],fill=ink,width=5)
		if badge=='display':d.rectangle((5,5,67,65),outline=blue,width=3)
		if badge=='inline':d.line((2,36,16,36),fill=blue,width=3);d.line((57,36,70,36),fill=blue,width=3)
	elif base=='heading':
		d.line((14,11,14,59),fill=ink,width=7);d.line((48,11,48,59),fill=ink,width=7);d.line((14,35,48,35),fill=ink,width=6)
		d.line((7,66,62,66),fill=blue,width=4)
	elif base=='figure':
		d.rectangle((7,10,65,62),fill=paper,outline=ink,width=4);d.ellipse((43,18,55,30),fill='#e8bb59')
		d.line([(11,55),(28,33),(40,49),(50,39),(61,55)],fill=green,width=4)
	elif base=='table':
		d.rectangle((6,10,66,62),fill=paper,outline=ink,width=3);d.rectangle((7,11,65,25),fill=blue)
		for x in (26,46):d.line((x,10,x,62),fill=ink,width=3)
		for y in (26,44):d.line((6,y,66,y),fill=ink,width=3)
	elif base=='link':
		d.rounded_rectangle((5,31,43,57),radius=11,outline=ink,width=5);d.rounded_rectangle((30,15,67,41),radius=11,outline=ink,width=5)
		d.line((25,42,47,30),fill=blue,width=5)
	elif base=='code':
		d.line([(23,15),(7,35),(23,55)],fill=ink,width=5);d.line([(49,15),(65,35),(49,55)],fill=ink,width=5)
		d.line((43,9,29,62),fill=green,width=4)
	elif base in ('split','panels','toolbar','dock','terminal','computer'):
		if base=='panels':d.rectangle((4,5,51,47),fill=blue,outline=ink,width=3)
		d.rectangle((10,17,66,62),fill=paper,outline=ink,width=3)
		if base=='split':
			if badge=='horizontal':d.line((10,39,66,39),fill=ink,width=4)
			else:d.line((38,17,38,62),fill=ink,width=4)
		elif base=='toolbar':
			for x in (16,32,48):d.rectangle((x,25,x+10,35),fill=blue,outline=ink,width=2)
		elif base=='dock':
			box={'left':(11,18,27,61),'right':(49,18,65,61),'top':(11,18,65,31),'bottom':(11,48,65,61)}[badge];d.rectangle(box,fill=blue)
		elif base=='terminal':d.polygon([(17,28),(27,37),(17,46)],outline=ink,fill=blue);d.line((34,48,49,48),fill=ink,width=3)
		elif base=='computer':d.line((26,68,51,68),fill=ink,width=4)
	elif base in ('book','outline','lines'):
		if base=='book':
			d.rectangle((7,8,61,64),fill=paper,outline=ink,width=3);d.rectangle((7,8,17,64),fill=blue,outline=ink,width=2)
		for n,y in enumerate((20,33,46,59)):d.line((24 if base=='book' else 12+n*5 if base=='outline' else 10,y,59,y),fill=ink,width=3)
	elif base=='chart':
		for x,y in ((12,40),(30,23),(48,10)):d.rectangle((x,y,x+12,61),fill=blue,outline=ink,width=3)
	elif base=='play':d.polygon([(18,9),(63,36),(18,63)],fill=green,outline=ink,width=3)
	elif base=='stop':d.rectangle((13,13,59,59),fill=red,outline=ink,width=3)
	elif base=='trash':
		d.rectangle((18,21,54,63),fill=blue,outline=ink,width=3);d.line((11,17,61,17),fill=ink,width=4);d.rectangle((28,8,44,16),outline=ink,width=3)
	elif base=='info':
		d.ellipse((7,7,65,65),fill=blue,outline=ink,width=3);d.ellipse((33,17,39,23),fill=paper);d.line((36,30,36,53),fill=paper,width=6)
	if badge and badge not in ('display','inline','horizontal','vertical','left','right','top','bottom'):
		d.ellipse((39,39,71,71),fill=paper,outline=ink,width=2)
		if badge in ('reload','clock'):
			d.ellipse((45,45,65,65),outline=green,width=3)
			if badge=='clock':d.line([(55,47),(55,55),(61,55)],fill=ink,width=2)
			else:d.polygon([(65,43),(69,53),(59,51)],fill=green)
		elif badge=='pen':d.line((47,63,63,47),fill='#bb8524',width=6);d.polygon([(44,66),(46,59),(51,64)],fill=ink)
		elif badge in ('stack','copy'):
			d.rectangle((45,44,61,59),fill=blue,outline=ink,width=2);d.rectangle((50,49,66,64),fill=paper,outline=ink,width=2)
		elif badge=='document':d.rectangle((47,44,63,65),fill=paper,outline=ink,width=2);d.line((50,54,60,54),fill=blue,width=2)
		elif badge=='panel':d.rectangle((44,46,66,64),fill=paper,outline=ink,width=2);d.rectangle((44,46,66,51),fill=blue)
		elif badge in ('play','>','in','down','up','<'):
			points=[(47,45),(65,55),(47,65)]
			if badge in ('down','in'):points=[(45,48),(65,48),(55,65)]
			if badge=='up':points=[(45,63),(65,63),(55,45)]
			if badge=='<':points=[(65,45),(47,55),(65,65)]
			d.polygon(points,fill=green,outline=ink,width=2)
		elif badge=='x':d.line((48,48,63,63),fill=red,width=4);d.line((63,48,48,63),fill=red,width=4)
		elif badge=='arrows':d.line([(45,50),(65,50),(61,46)],fill=green,width=3);d.line([(65,61),(45,61),(49,65)],fill=green,width=3)
		elif badge in ('new','save'):
			d.rectangle((47,45,63,65),fill=blue if badge=='save' else paper,outline=ink,width=2);d.line((50,55,60,55),fill=green,width=3)
		else:
			font=ImageFont.load_default()
			try:box=font.getbbox(badge)
			except UnicodeEncodeError:badge='?';box=font.getbbox(badge)
			glyph=Image.new('RGBA',(max(1,box[2]-box[0]),max(1,box[3]-box[1])))
			ImageDraw.Draw(glyph).text((-box[0],-box[1]),badge,font=font,fill=green)
			height=20 if len(badge)==1 else 14;width=min(24,max(1,round(glyph.width*height/glyph.height)))
			glyph=glyph.resize((width,height),Image.Resampling.LANCZOS);image.alpha_composite(glyph,(55-width//2,55-height//2))
	buffer=BytesIO();image.resize((18,18),Image.Resampling.LANCZOS).save(buffer,format='PNG');return buffer.getvalue()


def menu_icon(master: tk.Misc, label: str) -> ImageTk.PhotoImage:
	"""Retain a bounded interpreter-local cache of menu images.

	Parameters
	----------
	master : tkinter.Misc
		Widget in the menu's interpreter.
	label : str
		Action label used by the artwork catalog.

	Returns
	-------
	PIL.ImageTk.PhotoImage
		Image also pinned by the popup while displayed.
	"""
	root=master._root()
	if not hasattr(root,'menu_icon_images'):
		root.menu_icon_images=OrderedDict()
		root.bind('<Destroy>',lambda event:root.menu_icon_images.clear() if event.widget is root else None,add=True)
	cache=root.menu_icon_images
	if label not in cache:
		with Image.open(BytesIO(icon_png(label))) as image:cache[label]=ImageTk.PhotoImage(image,master=root)
	cache.move_to_end(label)
	while len(cache)>128:cache.popitem(last=False)
	return cache[label]
