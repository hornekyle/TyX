"""Small shared file-type icons for archive trees and file navigation."""
from __future__ import annotations
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
from tyx.application.file_types import file_type


def file_icon_key(name: str, *, folder: bool=False) -> str:
	"""Classify a file without accessing the filesystem.

	Parameters
	----------
	name : str
		File or archive-member name.
	folder : bool, optional
		Whether the item is a directory.

	Returns
	-------
	str
		Stable icon-cache key.
	"""
	kind=file_type(name)
	return 'folder' if folder else kind.key if kind is not None else 'file'


def file_icons(master: tk.Misc) -> dict[str,ImageTk.PhotoImage]:
	"""Draw one compact icon per file category, retained by the caller.

	Parameters
	----------
	master : tkinter.Misc
		Owning Tcl interpreter's widget.

	Returns
	-------
	dict of str to PIL.ImageTk.PhotoImage
		Folder, project, source, PDF, image and generic file images.
	"""
	icons={};ink='#46515b'
	for key,color in (('folder','#e8bb59'),('typz','#a88bc0'),('typst','#57a6a1'),('markdown','#699dcc'),('lyx','#a18b63'),('pdf','#ce7070'),('image','#78ad78'),('file','#a3aeb6')):
		image=Image.new('RGBA',(72,72));draw=ImageDraw.Draw(image)
		if key=='folder':
			draw.polygon([(5,17),(28,17),(36,25),(66,25),(66,61),(5,61)],fill=color,outline=ink,width=3)
			draw.polygon([(5,61),(13,32),(69,32),(61,61)],fill='#f7d77d',outline=ink,width=3)
		else:
			draw.polygon([(15,5),(44,5),(60,21),(60,66),(15,66)],fill='#fff8e7',outline=ink,width=3)
			draw.polygon([(44,5),(44,21),(60,21)],fill=color,outline=ink,width=2)
			if key=='image':
				draw.rectangle((21,31,54,56),fill='#d9e9f0');draw.ellipse((42,34,49,41),fill='#e8bb59')
				draw.polygon([(21,56),(32,40),(42,50),(48,45),(54,56)],fill=color)
			elif key=='typz':
				for y in range(27,58,7):draw.rectangle((30,y,37,y+4),fill=color);draw.rectangle((38,y+3,45,y+7),fill=ink)
			else:
				draw.rectangle((20,30,55,37),fill=color)
				for y in (44,51,58):draw.line((23,y,51,y),fill=color,width=3)
		icons[key]=ImageTk.PhotoImage(image.resize((18,18),Image.Resampling.LANCZOS),master=master)
	return icons
