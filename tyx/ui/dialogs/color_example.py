"""Isolated color examples with rendered equations and an inline element."""
from __future__ import annotations
from io import BytesIO
from typing import TYPE_CHECKING
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from tyx.services.rendering import Request

if TYPE_CHECKING:
	from tyx.ui.app import Application


class ColorExample(ttk.Frame):
	"""Preview every editor color without modifying application preferences.

	Parameters
	----------
	master : tkinter.Misc
		Preferences preview pane.
	app : Application
		Renderer and existing editor fonts.
	colors : dict of str to str
		Validated draft colors, independent of the live document palette.
	"""
	def __init__(self, master: tk.Misc, app: Application, colors: dict[str,str]) -> None:
		"""Initialize the color example.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		app : Application
			Application or editor controller that owns the operation.
		colors : dict[str, str]
			Editor palette mapping display roles to color values.
		"""
		super().__init__(master)
		self.app=app;self.colors=colors;self.closing=False
		self.bind('<Map>',self.shown,add=True)
		self.bind('<Unmap>',self.hidden,add=True)
		self.requests: dict[str,Request]={};self.photos: dict[str,ImageTk.PhotoImage]={};self.image_keys: dict[str,str]={}
		self.tag_roles: dict[str,tuple[str,str]]={}
		self.widget_roles: dict[str,list[tuple[tk.Widget,str]]]={}
		self.columnconfigure(1,weight=1);self.rowconfigure(0,weight=1)
		self.gutter=tk.Canvas(self,width=30,highlightthickness=0)
		self.gutter.grid(row=0,column=0,sticky='ns')
		self.text=tk.Text(self,width=46,height=22,wrap='word',font=app.active_tab.fonts['text'],padx=6,pady=5,highlightthickness=1,exportselection=False)
		self.text.grid(row=0,column=1,sticky='nsew')
		self.scroll=ttk.Scrollbar(self,command=self.text.yview);self.scroll.grid(row=0,column=2,sticky='ns')
		self.text.configure(yscrollcommand=self.scrolled)
		self.text.bind('<Configure>',self.resize,add=True)
		for role,option in (('background','background'),('foreground','foreground'),('cursor','insertbackground'),('border','highlightbackground'),('focus_border','highlightcolor')):
			self.widget_roles.setdefault(role,[]).append((self.text,option))
		self.widget_roles['gutter_background']=[(self.gutter,'background')]
		self.add('Heading example\n','headings',font=app.active_tab.fonts['heading'])
		self.add('Normal text, with a cursor ');self.add('│','cursor');self.add('\n')
		self.add('Selected text','selection_foreground',background='selection_background');self.add('  ')
		self.add('Inactive selection\n','foreground',background='inactive_selection_background')
		self.add('#command()[body]','commands',font=app.active_tab.fonts['raw']);self.add(' ');self.add('<label> @label\n','labels')
		self.add('- ','lists',font=app.active_tab.fonts['strong']);self.add('Itemized list\n')
		self.add('/ Term:','lists',font=app.active_tab.fonts['strong']);self.add(' Definition\n')
		self.add('// Comment example\n','comment',font=app.active_tab.fonts['raw'])
		self.add('Inline raw: ');self.add('`raw text`\n','raw_inline',font=app.active_tab.fonts['raw'])
		self.add('```python\nprint("block raw")\n```\n','raw_block',font=app.active_tab.fonts['raw'])
		self.add('Spelling: ');self.add('misspelled example\n','spelling',underline=True)
		self.add('Inline equation: ')
		self.equation_frames: dict[str,tk.Frame]={};self.equation_labels: dict[str,tk.Label]={}
		for kind in ('inline','display'):
			if kind=='display':self.add('\nDisplay equation:\n')
			box=tk.Frame(self.text,padx=1,pady=1,borderwidth=0)
			label=tk.Label(box,text='Rendering…',padx=0,pady=0,borderwidth=0,anchor='w')
			label.pack(fill='both',expand=True)
			self.equation_frames[kind]=box;self.equation_labels[kind]=label
			self.text.window_create('end-1c',window=box,padx=1,pady=2)
			background='equation_background' if kind=='inline' else 'display_equation_background'
			border='inline_equation_border' if kind=='inline' else 'display_equation_border'
			self.widget_roles[background]=[(label,'background')]
			self.widget_roles[border]=[(box,'background')]
			self.widget_roles.setdefault('equation_foreground',[]).append((label,'foreground'))
			if kind=='display':box.pack_propagate(False)
		self.add('\nInline element:\n')
		self.inline_element=tk.Frame(self.text,highlightthickness=1,borderwidth=0)
		indicator=tk.Label(self.inline_element,text='#note(title: [Example])',anchor='w',padx=5,pady=3,font=app.active_tab.fonts['raw'])
		indicator.pack(fill='x')
		divider=tk.Frame(self.inline_element,height=1);divider.pack(fill='x')
		body=tk.Label(self.inline_element,text='Inline element body',anchor='w',padx=5,pady=5)
		body.pack(fill='x')
		self.widget_roles['folded_background']=[(self.inline_element,'background'),(indicator,'background'),(body,'background')]
		self.widget_roles['folded_indicator']=[(indicator,'foreground')]
		self.widget_roles['folded_foreground']=[(body,'foreground')]
		self.widget_roles['folded_border']=[(self.inline_element,'highlightbackground'),(self.inline_element,'highlightcolor'),(divider,'background')]
		self.text.window_create('end-1c',window=self.inline_element,padx=1,pady=3)
		self.add('\nHelp: ');self.add('code example','raw_inline',background='help_code_background',font=app.active_tab.fonts['raw']);self.add(' ');self.add('documentation link\n','help_link',underline=True)
		self.add('Editor-only comparison line\n','foreground',background='merge_editor_background')
		self.add('Disk-only comparison line\n','foreground',background='merge_disk_background')
		self.add('Border examples: ')
		for role,title in (('border','Editor'),('focus_border','Focused')):
			label=tk.Label(self.text,text=title,padx=4,highlightthickness=1,borderwidth=0)
			self.widget_roles[role].extend(((label,'highlightbackground'),(label,'highlightcolor')))
			self.widget_roles['background'].append((label,'background'));self.widget_roles['foreground'].append((label,'foreground'))
			self.text.window_create('end-1c',window=label,padx=3,pady=2)
		self.text.configure(state='disabled')
		self.update_colors(colors)

	def add(self, value: str, foreground: str | None=None, *, background: str | None=None, font: object=None, underline: bool=False) -> None:
		"""Add the color example.

		Parameters
		----------
		value : str
			Value to validate, assign or convert.
		foreground : str | None, optional
			Foreground used by this operation.
		background : str | None, optional
			Background used by this operation.
		font : object, optional
			Font used to measure or display the text.
		underline : bool, optional
			Whether to enable underline for this operation.
		"""
		start=self.text.index('end-1c');self.text.insert('end-1c',value)
		if foreground is None and background is None:return
		tag='sample_'+str(len(self.tag_roles));self.tag_roles[tag]=(foreground or 'foreground',background or '')
		self.text.tag_add(tag,start,'end-1c')
		if font is not None:self.text.tag_configure(tag,font=font)
		if underline:self.text.tag_configure(tag,underline=True)

	def update_colors(self, colors: dict[str,str]) -> None:
		"""Apply draft colors and request only changed equation images.

		Parameters
		----------
		colors : dict of str to str
			Validated preview colors.
		"""
		self.colors=colors
		for role,targets in self.widget_roles.items():
			for widget,option in targets:widget.configure(**{option:colors[role]})
		for tag,(foreground,background) in self.tag_roles.items():
			self.text.tag_configure(tag,foreground=colors[foreground],**({'background':colors[background]} if background else {}))
		self.text.configure(selectbackground=colors['selection_background'],selectforeground=colors['selection_foreground'],inactiveselectbackground=colors['inactive_selection_background'])
		changed=False
		for kind,source in (('inline','$α + β$'),('display','$ frac(a, b) = sum_(i=1)^n x_i $')):
			background=colors['equation_background' if kind=='inline' else 'display_equation_background']
			math=self.app.preferences.editor_fonts['math']
			request=Request(source,foreground=colors['equation_foreground'],background=background,zoom=self.app.active_tab.zoom,math_family=str(math['family']),math_size=int(math['size']),math_weight=str(math['weight']),math_style='italic' if math['slant']=='italic' else 'normal')
			if self.requests.get(kind)!=request:self.requests[kind]=request;changed=True
		visible=self.winfo_ismapped()
		if visible and (changed or self not in self.app.previews.auxiliary_requests):
			self.app.previews.auxiliary_requests[self]=tuple(self.requests.values())
			self.app.queue_rendering()
		self.resize();self.draw_gutter()
		if visible:self.deliver_previews()

	def shown(self, event: tk.Event) -> None:
		"""Schedule example previews when the color page becomes visible.

		Parameters
		----------
		event : tk.Event
			Event that triggered this handler; omitted for a direct call.
		"""
		if event.widget is self and not self.closing:self.update_colors(self.colors)

	def hidden(self, event: tk.Event) -> None:
		"""Release render requests when the preview page is hidden."""
		if event.widget is self and not self.closing:self.unregister()

	def unregister(self) -> None:
		"""Remove this consumer from the shared render queue."""
		registered=self.app.previews.auxiliary_requests.pop(self,None)
		if registered is not None and not getattr(self.app,'_closing',False):self.app.queue_rendering()

	def deliver_previews(self) -> None:
		"""Present newly available results from the shared renderer."""
		if self.closing or not self.winfo_ismapped():return
		changed=False
		for kind,request in self.requests.items():
			if self.image_keys.get(kind)==request.key:continue
			result=self.app.previews.render_result(request.key)
			if result is None:continue
			label=self.equation_labels[kind]
			if result.error:label.configure(text=request.equation,image='')
			else:
				try:
					with Image.open(BytesIO(result.png)) as image:self.photos[kind]=ImageTk.PhotoImage(image.convert('RGBA'),master=self)
					label.configure(image=self.photos[kind],text='')
				except (OSError,ValueError,tk.TclError,Image.DecompressionBombError):
					label.configure(text=request.equation,image='')
			self.image_keys[kind]=request.key;changed=True
		if changed:self.resize();self.draw_gutter()

	def resize(self, event: tk.Event | None=None) -> None:
		"""Resize the color example.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.closing or not self.equation_frames:return
		box=self.equation_frames['display'];label=self.equation_labels['display']
		width=max(40,self.text.winfo_width()-20);height=max(1,label.winfo_reqheight())+2
		if int(box.cget('width'))!=width or int(box.cget('height'))!=height:box.configure(width=width,height=height)

	def scrolled(self, first: str, last: str) -> None:
		"""Update the example gutter and visible preview state after scrolling.

		Parameters
		----------
		first : str
			First value or interval in the operation.
		last : str
			Last value or interval in the operation.
		"""
		self.scroll.set(first,last);self.draw_gutter()

	def draw_gutter(self) -> None:
		"""Draw the gutter."""
		if self.closing:return
		self.gutter.delete('all')
		if not hasattr(self,'colors'):return
		for line in range(1,int(self.text.index('end-1c').split('.')[0])+1):
			box=self.text.dlineinfo(f'{line}.0')
			if box is not None:self.gutter.create_text(25,box[1],text=str(line),anchor='ne',fill=self.colors['gutter_foreground'],font=self.app.active_tab.fonts['small'])

	def destroy(self) -> None:
		"""Destroy the color example and release its resources."""
		self.closing=True
		self.text.configure(yscrollcommand='')
		self.photos.clear()
		self.unregister()
		super().destroy()
