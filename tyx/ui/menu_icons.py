"""Distinct action artwork shared by local menus and desktop menu export."""
from __future__ import annotations
from collections import OrderedDict
from functools import lru_cache
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont
from tyx.ui.chrome_icons import packed_icon, photo_from_png, png_bytes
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
	'build archive':('archive','play'), 'build archive with python-typst':('archive','play'), 'configuration':('sliders',''),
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
	# Git actions use pictograms rather than generic two-letter document badges.
	'git':('git-branch',''), 'git panel':('git-status',''),
	'git history':('git-history',''), 'refresh status':('git-refresh',''),
	'commit current file':('git-commit',''), 'commit selected files':('git-commit-stack',''),
	'repository information':('git-repository','info'),
	'initialize embedded repository':('git-repository','add'),
	'show git':('git-status','panel'), 'show git history':('git-history','panel'),
	'compare with parent':('git-compare',''), 'copy file path':('folder','copy'),
	'copy commit hash':('copy','#'), 'copy commit subject':('copy','subject'),
	'save committed version as':('save','down'),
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


class _IconPainter:
	"""Draw base artwork and badges on a single antialiasing canvas."""

	ink, blue, paper, green, red = '#284a63', '#82aec9', '#fff8e7', '#438b4b', '#bc4942'

	def __init__(self, base: str, badge: str) -> None:
		"""Create a drawing context for one semantic icon.

		Parameters
		----------
		base : str
			Base artwork identifier.
		badge : str
			Semantic badge identifier.
		"""
		self.base, self.badge = base, badge
		self.image = Image.new('RGBA', (72,72))
		self.draw = ImageDraw.Draw(self.image)

	def _draw_document(self) -> None:
		"""Draw the document base artwork."""
		if self.base=='copy':self.draw.rectangle((7,7,43,53),fill=self.blue,outline=self.ink,width=3)
		if self.base=='paste':self.draw.rectangle((6,6,53,60),fill='#e8bb59',outline=self.ink,width=3)
		self.draw.polygon([(17,7),(47,7),(61,21),(61,65),(17,65)],fill=self.paper,outline=self.ink,width=3)
		self.draw.line([(47,7),(47,21),(61,21)],fill=self.ink,width=3)
		if self.base=='archive':
			for y in range(27,59,8):self.draw.rectangle((30,y,37,y+4),fill=self.blue);self.draw.rectangle((38,y+3,45,y+7),fill=self.ink)
		else:
			for y in (31,41,51):self.draw.line((25,y,51,y),fill=self.blue,width=3)

	def _draw_folder(self) -> None:
		"""Draw the folder base artwork."""
		self.draw.polygon([(5,18),(27,18),(35,26),(64,26),(64,61),(5,61)],fill='#e8bb59',outline=self.ink,width=3)
		self.draw.polygon([(5,61),(14,33),(69,33),(61,61)],fill='#f7d77d',outline=self.ink,width=3)

	def _draw_save(self) -> None:
		"""Draw the save base artwork."""
		self.draw.polygon([(9,7),(53,7),(65,19),(65,65),(9,65)],fill=self.blue,outline=self.ink,width=3)
		self.draw.rectangle((21,7,49,28),fill=self.paper,outline=self.ink,width=3);self.draw.rectangle((20,43,53,65),fill=self.paper,outline=self.ink,width=3)

	def _draw_tab(self) -> None:
		"""Draw the tab base artwork."""
		self.draw.rectangle((6,16,66,60),fill=self.paper,outline=self.ink,width=3);self.draw.rectangle((8,11,39,27),fill=self.blue,outline=self.ink,width=3)

	def _draw_door(self) -> None:
		"""Draw the door base artwork."""
		self.draw.rectangle((12,7,48,65),fill=self.paper,outline=self.ink,width=3);self.draw.polygon([(16,11),(40,19),(40,62),(16,65)],fill=self.blue,outline=self.ink,width=3)

	def _draw_history(self) -> None:
		"""Draw the history base artwork."""
		self.draw.arc((12,17,62,62),20,300,fill=self.ink,width=7)
		self.draw.polygon([(4,23),(27,9),(24,38)],fill=self.blue,outline=self.ink,width=2)
		if self.base=='redo':self.image=self.image.transpose(Image.Transpose.FLIP_LEFT_RIGHT);self.draw=ImageDraw.Draw(self.image)

	def _draw_cut(self) -> None:
		"""Draw the cut base artwork."""
		self.draw.ellipse((8,43,28,63),outline=self.ink,width=4);self.draw.ellipse((41,43,61,63),outline=self.ink,width=4)
		self.draw.line((22,47,54,9),fill=self.ink,width=4);self.draw.line((46,47,16,9),fill=self.ink,width=4)

	def _draw_selection(self) -> None:
		"""Draw the selection base artwork."""
		for x in (8,24,40,56):self.draw.line((x,8,x+8,8),fill=self.ink,width=3);self.draw.line((x,64,x+8,64),fill=self.ink,width=3)
		for y in (8,24,40,56):self.draw.line((8,y,8,y+8),fill=self.ink,width=3);self.draw.line((64,y,64,y+8),fill=self.ink,width=3)
		self.draw.rectangle((20,24,52,48),fill=self.blue)

	def _draw_find(self) -> None:
		"""Draw the find base artwork."""
		self.draw.ellipse((7,7,48,48),fill='#d9e9f0',outline=self.ink,width=5);self.draw.line((44,44,65,65),fill=self.ink,width=8)

	def _draw_settings(self) -> None:
		"""Draw the settings base artwork."""
		if self.base=='gear':
			for angle in range(0,360,45):self.draw.arc((9,9,63,63),angle,angle+26,fill=self.ink,width=10)
			self.draw.ellipse((19,19,53,53),fill=self.blue,outline=self.ink,width=4);self.draw.ellipse((29,29,43,43),fill=self.paper,outline=self.ink,width=3)
		else:
			for x,y in ((16,26),(36,47),(56,19)):self.draw.line((x,7,x,65),fill=self.ink,width=3);self.draw.rectangle((x-6,y-6,x+6,y+6),fill=self.blue,outline=self.ink,width=3)

	def _draw_equation(self) -> None:
		"""Draw the equation base artwork."""
		self.draw.line([(50,15),(23,15),(39,35),(23,57),(50,57)],fill=self.ink,width=5)
		if self.badge=='display':self.draw.rectangle((5,5,67,65),outline=self.blue,width=3)
		if self.badge=='inline':self.draw.line((2,36,16,36),fill=self.blue,width=3);self.draw.line((57,36,70,36),fill=self.blue,width=3)

	def _draw_heading(self) -> None:
		"""Draw the heading base artwork."""
		self.draw.line((14,11,14,59),fill=self.ink,width=7);self.draw.line((48,11,48,59),fill=self.ink,width=7);self.draw.line((14,35,48,35),fill=self.ink,width=6)
		self.draw.line((7,66,62,66),fill=self.blue,width=4)

	def _draw_figure(self) -> None:
		"""Draw the figure base artwork."""
		self.draw.rectangle((7,10,65,62),fill=self.paper,outline=self.ink,width=4);self.draw.ellipse((43,18,55,30),fill='#e8bb59')
		self.draw.line([(11,55),(28,33),(40,49),(50,39),(61,55)],fill=self.green,width=4)

	def _draw_table(self) -> None:
		"""Draw the table base artwork."""
		self.draw.rectangle((6,10,66,62),fill=self.paper,outline=self.ink,width=3);self.draw.rectangle((7,11,65,25),fill=self.blue)
		for x in (26,46):self.draw.line((x,10,x,62),fill=self.ink,width=3)
		for y in (26,44):self.draw.line((6,y,66,y),fill=self.ink,width=3)

	def _draw_link(self) -> None:
		"""Draw the link base artwork."""
		self.draw.rounded_rectangle((5,31,43,57),radius=11,outline=self.ink,width=5);self.draw.rounded_rectangle((30,15,67,41),radius=11,outline=self.ink,width=5)
		self.draw.line((25,42,47,30),fill=self.blue,width=5)

	def _draw_code(self) -> None:
		"""Draw the code base artwork."""
		self.draw.line([(23,15),(7,35),(23,55)],fill=self.ink,width=5);self.draw.line([(49,15),(65,35),(49,55)],fill=self.ink,width=5)
		self.draw.line((43,9,29,62),fill=self.green,width=4)

	def _draw_window(self) -> None:
		"""Draw the window base artwork."""
		if self.base=='panels':self.draw.rectangle((4,5,51,47),fill=self.blue,outline=self.ink,width=3)
		self.draw.rectangle((10,17,66,62),fill=self.paper,outline=self.ink,width=3)
		if self.base=='split':
			if self.badge=='horizontal':self.draw.line((10,39,66,39),fill=self.ink,width=4)
			else:self.draw.line((38,17,38,62),fill=self.ink,width=4)
		elif self.base=='toolbar':
			for x in (16,32,48):self.draw.rectangle((x,25,x+10,35),fill=self.blue,outline=self.ink,width=2)
		elif self.base=='dock':
			box={'left':(11,18,27,61),'right':(49,18,65,61),'top':(11,18,65,31),'bottom':(11,48,65,61)}[self.badge];self.draw.rectangle(box,fill=self.blue)
		elif self.base=='terminal':self.draw.polygon([(17,28),(27,37),(17,46)],outline=self.ink,fill=self.blue);self.draw.line((34,48,49,48),fill=self.ink,width=3)
		elif self.base=='computer':self.draw.line((26,68,51,68),fill=self.ink,width=4)

	def _draw_text(self) -> None:
		"""Draw the text base artwork."""
		if self.base=='book':
			self.draw.rectangle((7,8,61,64),fill=self.paper,outline=self.ink,width=3);self.draw.rectangle((7,8,17,64),fill=self.blue,outline=self.ink,width=2)
		for n,y in enumerate((20,33,46,59)):self.draw.line((24 if self.base=='book' else 12+n*5 if self.base=='outline' else 10,y,59,y),fill=self.ink,width=3)

	def _draw_chart(self) -> None:
		"""Draw the chart base artwork."""
		for x,y in ((12,40),(30,23),(48,10)):self.draw.rectangle((x,y,x+12,61),fill=self.blue,outline=self.ink,width=3)

	def _draw_play(self) -> None:
		"""Draw the play base artwork."""
		self.draw.polygon([(18,9),(63,36),(18,63)],fill=self.green,outline=self.ink,width=3)

	def _draw_stop(self) -> None:
		"""Draw the stop base artwork."""
		self.draw.rectangle((13,13,59,59),fill=self.red,outline=self.ink,width=3)

	def _draw_trash(self) -> None:
		"""Draw the trash base artwork."""
		self.draw.rectangle((18,21,54,63),fill=self.blue,outline=self.ink,width=3);self.draw.line((11,17,61,17),fill=self.ink,width=4);self.draw.rectangle((28,8,44,16),outline=self.ink,width=3)

	def _draw_info(self) -> None:
		"""Draw the info base artwork."""
		self.draw.ellipse((7,7,65,65),fill=self.blue,outline=self.ink,width=3);self.draw.ellipse((33,17,39,23),fill=self.paper);self.draw.line((36,30,36,53),fill=self.paper,width=6)

	def _draw_git_branch(self) -> None:
		"""Draw a three-node branching revision graph."""
		self.draw.line((19,15,19,57),fill=self.ink,width=6)
		self.draw.line([(19,42),(52,42),(52,16)],fill=self.ink,width=6,joint='curve')
		for x,y in ((19,15),(19,57),(52,16)):
			self.draw.ellipse((x-9,y-9,x+9,y+9),fill='#e3984f',outline=self.ink,width=3)

	def _draw_git_status(self) -> None:
		"""Draw a file-status panel with checkboxes and file rows."""
		self.draw.rounded_rectangle((6,7,66,65),radius=4,fill=self.paper,outline=self.ink,width=3)
		self.draw.rectangle((9,10,63,21),fill=self.blue)
		for y in (31,45,57):
			self.draw.rectangle((12,y-5,22,y+5),outline=self.ink,width=2)
			self.draw.line((29,y,57,y),fill=self.ink,width=3)
		for y in (31,45):
			self.draw.line([(12,y-1),(17,y+3),(25,y-7)],fill=self.green,width=4,joint='curve')

	def _draw_git_history(self) -> None:
		"""Draw a chronological list of revision nodes."""
		self.draw.line((16,12,16,60),fill=self.ink,width=5)
		for y,width in ((13,32),(36,25),(59,37)):
			self.draw.ellipse((8,y-8,24,y+8),fill=self.blue,outline=self.ink,width=3)
			self.draw.line((31,y-3,31+width,y-3),fill=self.ink,width=4)
			self.draw.line((31,y+5,49,y+5),fill=self.blue,width=3)

	def _draw_git_refresh(self) -> None:
		"""Draw two opposed circular arrows indicating a status refresh."""
		for start,end in ((195,337),(15,157)):
			self.draw.arc((10,10,62,62),start,end,fill=self.ink,width=9)
			self.draw.arc((10,10,62,62),start,end,fill=self.green,width=5)
		self.draw.polygon([(64,31),(48,19),(69,12)],fill=self.green,outline=self.ink,width=2)
		self.draw.polygon([(8,41),(24,53),(3,60)],fill=self.green,outline=self.ink,width=2)

	def _draw_git_commit(self) -> None:
		"""Draw a document or a deliberately stacked selection being committed."""
		if self.base=='git-commit-stack':
			self.draw.rounded_rectangle((5,5,43,50),radius=2,fill=self.blue,outline=self.ink,width=3)
			self.draw.rounded_rectangle((13,12,51,57),radius=2,fill='#e4edf5',outline=self.ink,width=3)
			x,y=21,19
		else:x,y=9,6
		self.draw.polygon([(x,y),(x+26,y),(x+38,y+12),(x+38,y+45),(x,y+45)],fill=self.paper,outline=self.ink,width=3)
		self.draw.line([(x+26,y),(x+26,y+12),(x+38,y+12)],fill=self.ink,width=3)
		for dy in (20,29,38):
			self.draw.line((x+7,y+dy,x+29,y+dy),fill=self.blue,width=3)
		self.draw.ellipse((39,39,69,69),fill=self.green,outline=self.ink,width=3)
		self.draw.line([(45,54),(51,60),(63,47)],fill=self.paper,width=5,joint='curve')

	def _draw_git_repository(self) -> None:
		"""Draw the repository object store, for information or initialization."""
		self.draw.rectangle((8,15,59,55),fill=self.blue,outline=self.ink,width=3)
		self.draw.ellipse((8,42,59,65),fill=self.blue,outline=self.ink,width=3)
		self.draw.rectangle((11,36,56,54),fill=self.blue)
		self.draw.arc((8,26,59,49),0,180,fill=self.ink,width=3)
		self.draw.ellipse((8,5,59,28),fill=self.paper,outline=self.ink,width=3)

	def _draw_git_compare(self) -> None:
		"""Draw parent and current versions with removed and added lines."""
		for x,color in ((4,self.red),(39,self.green)):
			self.draw.rounded_rectangle((x,7,x+29,64),radius=2,fill=self.paper,outline=self.ink,width=3)
			for y in (19,45,54):
				self.draw.line((x+6,y,x+23,y),fill=self.blue,width=3)
			self.draw.line((x+6,33,x+23,33),fill=color,width=5)
		self.draw.line((53,24,53,42),fill=self.green,width=4)

	def draw_badge(self) -> None:
		"""Overlay the badge without altering base-specific decorations."""
		if self.badge and self.badge not in ('display','inline','horizontal','vertical','left','right','top','bottom'):
			self.draw.ellipse((39,39,71,71),fill=self.paper,outline=self.ink,width=2)
			if self.badge in ('reload','clock'):
				self.draw.ellipse((45,45,65,65),outline=self.green,width=3)
				if self.badge=='clock':self.draw.line([(55,47),(55,55),(61,55)],fill=self.ink,width=2)
				else:self.draw.polygon([(65,43),(69,53),(59,51)],fill=self.green)
			elif self.badge=='info':
				self.draw.ellipse((52,44,58,50),fill=self.ink)
				self.draw.line((55,54,55,66),fill=self.ink,width=5)
			elif self.badge=='add':
				self.draw.line((45,55,65,55),fill=self.green,width=5)
				self.draw.line((55,45,55,65),fill=self.green,width=5)
			elif self.badge=='subject':
				for y in (48,55,62):self.draw.line((46,y,64 if y!=62 else 57,y),fill=self.ink,width=3)
			elif self.badge=='#':
				for x in (51,59):self.draw.line((x+2,44,x-2,66),fill=self.ink,width=3)
				for y in (51,59):self.draw.line((45,y,65,y),fill=self.green,width=3)
			elif self.badge=='pen':self.draw.line((47,63,63,47),fill='#bb8524',width=6);self.draw.polygon([(44,66),(46,59),(51,64)],fill=self.ink)
			elif self.badge in ('stack','copy'):
				self.draw.rectangle((45,44,61,59),fill=self.blue,outline=self.ink,width=2);self.draw.rectangle((50,49,66,64),fill=self.paper,outline=self.ink,width=2)
			elif self.badge=='document':self.draw.rectangle((47,44,63,65),fill=self.paper,outline=self.ink,width=2);self.draw.line((50,54,60,54),fill=self.blue,width=2)
			elif self.badge=='panel':self.draw.rectangle((44,46,66,64),fill=self.paper,outline=self.ink,width=2);self.draw.rectangle((44,46,66,51),fill=self.blue)
			elif self.badge in ('play','>','in','down','up','<'):
				points=[(47,45),(65,55),(47,65)]
				if self.badge in ('down','in'):points=[(45,48),(65,48),(55,65)]
				if self.badge=='up':points=[(45,63),(65,63),(55,45)]
				if self.badge=='<':points=[(65,45),(47,55),(65,65)]
				self.draw.polygon(points,fill=self.green,outline=self.ink,width=2)
			elif self.badge=='x':self.draw.line((48,48,63,63),fill=self.red,width=4);self.draw.line((63,48,48,63),fill=self.red,width=4)
			elif self.badge=='arrows':self.draw.line([(45,50),(65,50),(61,46)],fill=self.green,width=3);self.draw.line([(65,61),(45,61),(49,65)],fill=self.green,width=3)
			elif self.badge in ('new','save'):
				self.draw.rectangle((47,45,63,65),fill=self.blue if self.badge=='save' else self.paper,outline=self.ink,width=2);self.draw.line((50,55,60,55),fill=self.green,width=3)
			else:
				font=ImageFont.load_default()
				try:box=font.getbbox(self.badge)
				except UnicodeEncodeError:self.badge='?';box=font.getbbox(self.badge)
				glyph=Image.new('RGBA',(max(1,box[2]-box[0]),max(1,box[3]-box[1])))
				ImageDraw.Draw(glyph).text((-box[0],-box[1]),self.badge,font=font,fill=self.green)
				height=20 if len(self.badge)==1 else 14;width=min(24,max(1,round(glyph.width*height/glyph.height)))
				glyph=glyph.resize((width,height),Image.Resampling.LANCZOS);self.image.alpha_composite(glyph,(55-width//2,55-height//2))


_BASE_DRAWERS = {
	'document': _IconPainter._draw_document,
	'archive': _IconPainter._draw_document,
	'copy': _IconPainter._draw_document,
	'paste': _IconPainter._draw_document,
	'folder': _IconPainter._draw_folder,
	'save': _IconPainter._draw_save,
	'tab': _IconPainter._draw_tab,
	'door': _IconPainter._draw_door,
	'undo': _IconPainter._draw_history,
	'redo': _IconPainter._draw_history,
	'cut': _IconPainter._draw_cut,
	'select': _IconPainter._draw_selection,
	'find': _IconPainter._draw_find,
	'gear': _IconPainter._draw_settings,
	'sliders': _IconPainter._draw_settings,
	'equation': _IconPainter._draw_equation,
	'heading': _IconPainter._draw_heading,
	'figure': _IconPainter._draw_figure,
	'table': _IconPainter._draw_table,
	'link': _IconPainter._draw_link,
	'code': _IconPainter._draw_code,
	'split': _IconPainter._draw_window,
	'panels': _IconPainter._draw_window,
	'toolbar': _IconPainter._draw_window,
	'dock': _IconPainter._draw_window,
	'terminal': _IconPainter._draw_window,
	'computer': _IconPainter._draw_window,
	'book': _IconPainter._draw_text,
	'outline': _IconPainter._draw_text,
	'lines': _IconPainter._draw_text,
	'chart': _IconPainter._draw_chart,
	'play': _IconPainter._draw_play,
	'stop': _IconPainter._draw_stop,
	'trash': _IconPainter._draw_trash,
	'info': _IconPainter._draw_info,
	'git-branch': _IconPainter._draw_git_branch,
	'git-status': _IconPainter._draw_git_status,
	'git-history': _IconPainter._draw_git_history,
	'git-refresh': _IconPainter._draw_git_refresh,
	'git-commit': _IconPainter._draw_git_commit,
	'git-commit-stack': _IconPainter._draw_git_commit,
	'git-repository': _IconPainter._draw_git_repository,
	'git-compare': _IconPainter._draw_git_compare,
}


def draw_menu_icon(base: str, badge: str) -> Image.Image:
	"""Rasterize the original menu artwork for asset generation or a new badge."""
	painter = _IconPainter(base, badge)
	draw = _BASE_DRAWERS.get(base)
	if draw is not None:
		draw(painter)
	painter.draw_badge()
	return painter.image.resize((18,18), Image.Resampling.LANCZOS)


@lru_cache(maxsize=128)
def _icon_png(base: str, badge: str) -> bytes:
	"""Cache PNG artwork by its visual identity, not the action label."""
	data=packed_icon('menu',base+'/'+badge)
	return data if data is not None else png_bytes(draw_menu_icon(base,badge))


def icon_png(label: str) -> bytes:
	"""Return antialiased transparent PNG artwork for local and global menus.

	Parameters
	----------
	label : str
		Visible action or dynamic command label.

	Returns
	-------
	bytes
		PNG encoding of the corresponding 18-pixel icon.
	"""
	return _icon_png(*icon_key(label))


def menu_icon(master: tk.Misc, label: str) -> tk.PhotoImage:
	"""Retain a bounded interpreter-local cache of menu images.

	Parameters
	----------
	master : tkinter.Misc
		Widget in the menu's interpreter.
	label : str
		Action label used by the artwork catalog.

	Returns
	-------
	tkinter.PhotoImage
		Image also pinned by the popup while displayed.
	"""
	root=master._root()
	if not hasattr(root,'menu_icon_images'):
		root.menu_icon_images=OrderedDict()
		root.bind('<Destroy>',lambda event:root.menu_icon_images.clear() if event.widget is root else None,add=True)
	cache=root.menu_icon_images
	key=icon_key(label)
	if key not in cache:cache[key]=photo_from_png(root,_icon_png(*key))
	cache.move_to_end(key)
	while len(cache)>128:cache.popitem(last=False)
	return cache[key]
