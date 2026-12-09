"""Markdown decoration over the shared source editing and clipboard engine."""
from __future__ import annotations
from pathlib import Path
import re
import tkinter as tk
from urllib.parse import unquote, urlsplit
from PIL import Image, ImageTk
from tyx.ui.editor.text import WritingText, Segment
from tyx.ui.editor.colors import palette
from tyx.ui.editor.highlighting import configure_tag
from tyx.ui.editor.emphasis import highlight_emphasis
from tyx.core.markdown.index import MarkdownIndex
from tyx.core.source_types import Span

class MarkdownText(WritingText):
	STYLE_DELAY_MS=120
	style_timer: str | None=None

	def project(self, cursor: int=0) -> bool:
		"""Project the markdown text.

		Parameters
		----------
		cursor : int, optional
			Parser position or token cursor used to read source.

		Returns
		-------
		bool
			Whether the requested operation or condition succeeded.
		"""
		self.clear_image_previews()
		document=self.app.document;change=document.last_edit
		local=self._document is document and change is not None and change[0] is self._source and change[1] is document.text and len(change[2])==1
		self._projection_ready=False
		previews=[]
		if local:
			a,b,value=change[2][0]
			for span in getattr(self,'preview_images',()):
				if span.end<=a:previews.append(span)
				elif span.start>=b:
					delta=len(value)-(b-a);previews.append(Span(span.start+delta,span.end+delta,span.kind,span.name))
			first=self.widget_index(a);last=self.widget_index(b)
			self.raw('delete',first,last);self.raw('insert',first,value)
		else:
			self.raw('delete','1.0','end');self.raw('insert','1.0',document.text)
		self._source=document.text;self._document=document;self._projected_source_mode=self.app.source_mode.get()
		self.segments=[Segment(0,len(document.text),'1.0',str(self.raw('index','end-1c')))]
		self._refresh_segment_lookup()
		self.raw('mark','set','insert',self.widget_index(cursor));self.set_selection_anchor()
		self._projection_ready=True
		if self.style_timer is not None:self.after_cancel(self.style_timer);self.style_timer=None
		if local:
			if previews and not self.app.source_mode.get():self.show_image_previews(previews)
			self.style_timer=self.after(self.STYLE_DELAY_MS,self.style_source)
		else:self.style_source(refresh_navigation=False)
		self.spelling.schedule();self.event_generate('<<ProjectionChanged>>',when='tail')
		return local

	def style_source(self, *, refresh_navigation: bool=True) -> None:
		"""Style the source.

		Parameters
		----------
		refresh_navigation : bool, optional
			Whether to enable refresh navigation for this operation.
		"""
		if self.style_timer is not None:self.after_cancel(self.style_timer);self.style_timer=None
		if self._destroying or self._document is not self.app.document:return
		index=self.app.document.index
		if not isinstance(index,MarkdownIndex):return
		colors=palette(self);fonts=self.app.document_tab.fonts
		for tag in self.tag_names():
			if str(tag).startswith('md_wrap_'):self.tag_remove(tag,'1.0','end')
			elif str(tag).startswith(('md_','markup_')) or tag in ('heading','raw_block','raw_inline','comment','list_marker'):self.tag_remove(tag,'1.0','end')
		if self.app.source_mode.get():
			self.clear_image_previews()
			return
		for tag,options in (
			('heading',dict(font=fonts['heading'],foreground=colors['headings'])),
			('list_marker',dict(font=fonts['strong'],foreground=colors['lists'])),
			('md_quote',dict(foreground=colors['comment'])),
			('md_link',dict(foreground=colors['help_link'],underline=True)),
			('md_strike',dict(overstrike=True)),
			('raw_inline',dict(font=fonts['raw'],foreground=colors['raw_inline'])),
			('raw_block',dict(font=fonts['raw'],foreground=colors['raw_block'])),
			('comment',dict(font=fonts['raw'],foreground=colors['comment']))):configure_tag(self,tag,**options)
		for tag,spans in (('heading',index.headings),('md_link',index.links),('md_strike',index.strikes)):
			for span in spans:self.tag_add(tag,self.widget_index(span.start),self.widget_index(span.end))
		for span in index.markers:
			self.tag_add('md_quote' if span.kind=='quote' else 'list_marker',self.widget_index(span.start),self.widget_index(span.end))
		for number,item in enumerate(index.markdown_lists):
			tag=f'md_wrap_{number}';margin=fonts['text'].measure(index.source[item.start:item.body].expandtabs(4))
			configure_tag(self,tag,lmargin2=margin)
			self.tag_add(tag,self.widget_index(item.start),self.widget_index(item.end))
		highlight_emphasis(self)
		for span in (*index.raw,*index.comments):self.tag_add(span.kind,self.widget_index(span.start),self.widget_index(span.end))
		for tag in ('raw_inline','raw_block','comment','sel'):self.tag_raise(tag)
		self.show_image_previews(index.images)
		root=self.app.root_application
		if refresh_navigation and root.active_view is self.app:root.refresh_index();root.update_reference_access()

	def decorate_lists(self) -> None:
		"""Decorate the lists."""
		self.style_source()

	def destroy(self) -> None:
		"""Destroy the markdown text and release its resources."""
		if self.style_timer is not None:self.after_cancel(self.style_timer);self.style_timer=None
		if hasattr(self,'image_cache'):self.image_cache.clear()
		super().destroy()

	def clear_image_previews(self) -> None:
		"""Remove view-only windows before applying source edits."""
		for name in reversed(self.raw_indices('window','names')):
			position=self.raw('index',name)
			self.raw('delete',position,f'{position}+1c')
		for label in getattr(self,'image_labels',()):label.destroy()
		self.image_labels: list[tk.Label]=[]
		self.segments=[Segment(0,len(self._source),'1.0',self.raw('index','end-1c'))]
		self._refresh_segment_lookup()

	def show_image_previews(self, images: list[Span]) -> None:
		"""Display local Markdown images without adding bytes to the source.

		Parameters
		----------
		images : list of Span
			Current source image destinations.
		"""
		self.clear_image_previews()
		self.preview_images=images
		cache=getattr(self,'image_cache',{})
		self.image_cache: dict[tuple[object,...],ImageTk.PhotoImage | str]={}
		document=self.app.document
		directory=document.path.parent if document.path else Path.cwd()
		colors=palette(self);segments=[];start=0;first='1.0'
		for span in images:
			position=self.widget_index(span.end)
			destination=span.name or ''
			drive=bool(re.match(r'^[A-Za-z]:[\\/]',destination))
			path=Path(destination)
			try:
				parts=urlsplit('' if drive else destination)
				path=Path(unquote(destination if drive else parts.path))
				if not path.is_absolute():path=directory/path
				if parts.scheme and parts.scheme!='file':raise ValueError('Only local image files are supported')
				if parts.netloc:raise ValueError('Only local image files are supported')
				project_root=getattr(self.app.document_tab,'project_root','')
				if project_root and not path.resolve().is_relative_to(Path(project_root)):raise ValueError('Image is outside the archive project')
				stat=path.stat();key=(str(path.resolve()),stat.st_mtime_ns,stat.st_ctime_ns,stat.st_size,stat.st_ino,self.app.document_tab.zoom)
				result=self.image_cache.get(key,cache.get(key))
				if result is None:
					try:
						def load() -> Image.Image:
							"""Load the show image previews.

							Returns
							-------
							Image.Image
								Value produced by the requested operation.
							"""
							with Image.open(path) as image:
								image.thumbnail((max(1,round(640*self.app.document_tab.zoom/100)),max(1,round(480*self.app.document_tab.zoom/100))))
								return image.copy()
						result=self.app.root_application.shared_images.image(document,key,load).photo
					except (OSError,ValueError,Image.DecompressionBombError) as error:result=f'Image unavailable: {span.name}\n{error}'
			except (OSError,ValueError,Image.DecompressionBombError) as error:
				key=(str(path),str(error));result=f'Image unavailable: {span.name}\n{error}'
			self.image_cache[key]=result
			label=tk.Label(self,borderwidth=1,relief='solid',background=colors['folded_background'],foreground=colors['folded_foreground'],highlightthickness=1,highlightbackground=colors['folded_border'],padx=4,pady=2)
			if isinstance(result,str):label.configure(text=result,wraplength=480,justify='left')
			else:label.configure(image=result)
			self.image_labels.append(label)
			segments.append(Segment(start,span.end,first,position))
			self.raw('window','create',position,'-window',label,'-align','center','-padx',4,'-pady',4)
			last=self.raw('index',f'{position}+1c')
			segments.append(Segment(span.end,span.end,position,last,True))
			start=span.end;first=last
			self.segments=segments+[Segment(start,len(document.text),first,self.raw('index','end-1c'))]
			self._refresh_segment_lookup()
		self.segments=segments+[Segment(start,len(document.text),first,self.raw('index','end-1c'))]
		self._refresh_segment_lookup()
