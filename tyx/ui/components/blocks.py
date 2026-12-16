"""Recursive staged block editors for figures and configured commands."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING
from tyx.core.document import merge_renames
from tyx.core.syntax import Index
from tyx.ui.components.arguments import ArgumentField
from tyx.ui.components.fragments import FragmentSession
from tyx.ui.components.layout import component_content_width, track_component_position
from tyx.ui.editor.colors import palette
from tyx.ui.icons import IconButton

if TYPE_CHECKING:
	from tyx.core.source_types import Span
	from tyx.ui.editor.contracts import EditorContext
	import tyx.core.commands
	import tyx.core.figures


class InlineBlock(ttk.Frame):
	"""Shared staged block editor with recursive content, Apply, and Cancel.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	span : Span
		Half-open source range of the component or field.
	"""

	def __init__(self, master: tk.Misc, app: EditorContext, span: Span) -> None:
		"""Initialize the inline block.

		Parameters
		----------
		master : tk.Misc
			Parent Tk widget in the same Tcl interpreter.
		app : EditorContext
			Application or editor controller that owns the operation.
		span : Span
			Half-open source range identifying the affected construct.
		"""
		super().__init__(master, padding=3, relief="groove")
		self.app, self.span = app, span
		self.layout_timer = None
		self.content = ttk.Frame(self)
		self.content.pack(fill="both", expand=True)
		self.pack_propagate(False)
		self.editor_session = app
		self.block = self.find_block(app.document.index, span)
		self.source_mode=tk.BooleanVar(self,value=False)
		self.label = tk.StringVar(master=self, value=self.block.label.name if self.block.label else "")
		self.sessions = list(self.setup_first_field())
		body = ttk.LabelFrame(self.content, text="Body source", padding=1)
		body.pack(fill="both", expand=True, pady=1)
		self.body = FragmentSession(body, self, self.block.body)
		self.sessions.append(self.body)
		self.label_frame=ttk.LabelFrame(self.content,text="Label",padding=1)
		self.label_frame.pack(fill="x",pady=1)
		entry=self.label_entry=ttk.Entry(self.label_frame,textvariable=self.label,font=self.app.document_tab.fonts["strong"],foreground=palette(self)["labels"],style="EditorLabel.TEntry")
		entry.editor_label_field=True
		from tyx.ui.editor.colors import configure_label_style
		configure_label_style(self)
		entry.pack(fill="x",padx=2)
		entry.bind("<Control-Return>",lambda e:self.apply())
		entry.bind("<Escape>",lambda e:self.cancel())
		self.action_row=ttk.Frame(self.content)
		self.action_row.pack(fill="x",pady=(2,0));self.action_row.columnconfigure(0,weight=1)
		self.heading=ttk.Label(self.action_row,text=f"{self.block_name} · Apply commits nested edits · Cancel discards them")
		self.heading.grid(row=0,column=0,sticky="w")
		self.source_toggle=ttk.Checkbutton(self.action_row,text="Source view",variable=self.source_mode,command=self.toggle_source)
		self.source_toggle.grid(row=0,column=1,padx=4)
		apply_button=IconButton(self.action_row,text="Apply",command=self.apply)
		apply_button.grid(row=0,column=2)
		cancel_button=IconButton(self.action_row,text="Cancel",command=self.cancel)
		cancel_button.grid(row=0,column=3,padx=(4,0))
		self.action_controls=(self.source_toggle,apply_button,cancel_button)
		self.layout_binding = master.bind("<Configure>", self.schedule_layout, add=True)
		self.bind("<Configure>", lambda event:app.invalidate_layout(), add=True)
		track_component_position(self,self.schedule_layout)
		self.content.bind("<Configure>", self.schedule_layout, add=True)
		self.schedule_layout()

	def schedule_layout(self, event: tk.Event | None=None) -> None:
		"""Schedule the layout.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.layout_timer is None:
			self.layout_timer = self.after_idle(self.fit_to_editor)

	def fit_to_editor(self) -> None:
		"""Fit the to editor."""
		self.layout_timer = None
		self.app.root_application.references.layout_changed()
		width = component_content_width(self.master,self)
		wrap=max(40,width-26-sum(control.winfo_reqwidth() for control in self.action_controls)-12)
		if int(self.heading.cget('wraplength') or 0)!=wrap:self.heading.configure(wraplength=wrap)
		height = self.content.winfo_reqheight() + 8
		if int(self.cget("width")) != width or int(self.cget("height")) != height:
			self.configure(width=width, height=height)

	def toggle_source(self) -> None:
		"""Toggle the source."""
		if any(session.draft is not None for session in self.sessions):
			self.source_mode.set(False)
			self.app.status.set("Apply or cancel the nested component edit before switching views.")
			return
		for session in self.sessions:
			cursor=session.editor.source_offset("insert")
			session.editor.project(cursor);session.invalidate_layout()
		self.app.root_application.queue_rendering()
		self.app.root_application.update_reference_access()
		active=self.app.root_application.last_session
		(active if active in self.sessions else self.body).editor.focus_set()
		self.schedule_layout()

	def focus_editor(self) -> None:
		"""Focus the editor."""
		self.app.root_application.last_session = self.body
		self.body.editor.focus_set()
		root = self.app.root_application
		root.queue_reveal(self.body.editor)

	def apply(self, *, require_preview: bool=True) -> str:
		"""Apply the inline block.

		Parameters
		----------
		require_preview : bool, optional
			Require successful equation previews for manual Apply actions.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		for session in self.sessions:
			if session.draft is not None:
				session.draft.apply(require_preview=require_preview)
				if session.draft is not None:
					self.app.status.set("Finish the nested component edit before applying this block.")
					return "break"
		try:
			renames = {}
			for session in self.sessions:
				renames = merge_renames(renames, session.document.pending_renames)
			self.commit(renames)
		except ValueError as error:
			self.app.status.set(str(error))
			return "break"
		self.app.draft = None
		self.app.changed(min(self.span.start, len(self.app.document.text)))
		self.app.editor.focus_set()
		return "break"

	def cancel(self) -> str:
		"""Cancel the current inline block operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		return self.app.cancel_equation()

	def destroy(self) -> None:
		"""Destroy the inline block and release its resources."""
		if self.layout_timer is not None:
			self.after_cancel(self.layout_timer)
			self.layout_timer = None
		if self.master.winfo_exists():
			self.master.unbind("<Configure>", self.layout_binding)
		for session in getattr(self, "sessions", ()):
			session.auto_height.close()
		super().destroy()
		# Fragment controllers are not widgets. Break their owner cycles and
		# release Tk variables here rather than in an arbitrary GC thread.
		for session in getattr(self, "sessions", ()):
			session.source_mode = None
			session.owner = None
			session.editor.editor_session = None
			session.frame.editor_session = None
		self.label = self.source_mode = None


class InlineFigure(ArgumentField, InlineBlock):
	"""A figure with recursively editable caption and body fragments.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	span : Span
		Half-open source range of the component or field.
	"""

	block_name = "Figure"

	def find_block(self, index: Index, span: Span) -> tyx.core.figures.Figure:
		"""Find the block.

		Parameters
		----------
		index : Index
			Index identifying the requested item or source position.
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		tyx.core.figures.Figure
			Value produced by the requested operation.
		"""
		self.figure = next(item for item in index.figures if item.span == span)
		return self.figure

	def setup_first_field(self) -> tuple[FragmentSession, ...]:
		"""Return the setup first field for the inline figure.

		Returns
		-------
		tuple[FragmentSession, ...]
			The setup first field for the inline figure.
		"""
		caption = ttk.LabelFrame(self.content, text="Caption", padding=1)
		caption.pack(fill="both", expand=True, pady=1)
		self.caption = FragmentSession(caption, self, self.block.caption)
		self.setup_arguments(self.block.arguments_value,"Other arguments (Typst code, without caption or outer parentheses)")
		return (self.caption,)

	def commit(self, renames: dict[str, str]) -> None:
		"""Commit the inline figure.

		Parameters
		----------
		renames : dict[str, str]
			Mapping from previous label names to their replacement names.
		"""
		self.app.document.edit_figure(self.block, self.caption.document.serialized_text, self.body.document.serialized_text, self.label.get().strip(), renames, arguments=self.arguments_layout.serialize(self.arguments_text.get("1.0","end-1c")))


class InlineCommand(ArgumentField, InlineBlock):
	"""A configured command with raw Typst arguments and a recursive body.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	span : Span
		Half-open source range of the component or field.
	"""

	def find_block(self, index: Index, span: Span) -> tyx.core.commands.CustomCommand:
		"""Find the block.

		Parameters
		----------
		index : Index
			Index identifying the requested item or source position.
		span : Span
			Half-open source range identifying the affected construct.

		Returns
		-------
		tyx.core.commands.CustomCommand
			Value produced by the requested operation.
		"""
		block = next(item for item in index.custom_commands if item.span == span)
		self.block_name = "#" + block.name
		return block

	def setup_first_field(self) -> tuple[FragmentSession, ...]:
		"""Return the setup first field for the inline command.

		Returns
		-------
		tuple[FragmentSession, ...]
			The setup first field for the inline command.
		"""
		self.setup_arguments(self.block.arguments_value)
		return ()

	def commit(self, renames: dict[str, str]) -> None:
		"""Commit the inline command.

		Parameters
		----------
		renames : dict[str, str]
			Mapping from previous label names to their replacement names.
		"""
		self.app.document.edit_command(self.block, self.arguments_layout.serialize(self.arguments_text.get("1.0", "end-1c")), self.body.document.serialized_text, self.label.get().strip(), renames)
