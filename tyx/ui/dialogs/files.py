"""Classic file-manager dialogs built with Tkinter and the active ttk theme."""
from __future__ import annotations
from typing import Any, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
	import PIL.ImageTk
	import pathlib


from tyx.ui.icons import IconButton

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
import fnmatch
import os
from pathlib import Path
import string
import tkinter as tk
from tkinter import ttk
from tyx.ui.dialogs.prompts import messagebox, simpledialog

from tyx.ui.toolbar import Tooltip, file_navigation_icons
from tyx.platform.kde_places import read_places


def dialog_path(value: str | Path, base: str | Path | None=None) -> Path:
	"""Validate user paths before calling the filesystem or scheduling a scan.

	Parameters
	----------
	value : str or pathlib.Path
		User-entered filename or directory, before expansion and
		validation.
	base : str or pathlib.Path, optional
		Base folder used to resolve relative user input.

	Returns
	-------
	pathlib.Path
		Validated absolute chooser path.
	"""
	if '\0' in os.fspath(value):raise ValueError('The path contains an invalid character.')
	path=Path(value).expanduser()
	if not path.is_absolute():path=(base or Path.cwd())/path
	return Path(os.path.abspath(path))


def format_modified(value: float) -> str:
	"""Handle edits to the format.

	Parameters
	----------
	value : float
		Value to validate, assign or convert.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	try:return datetime.fromtimestamp(value).strftime('%Y-%m-%d %H:%M')
	except (OSError,ValueError,OverflowError):return 'Unknown'


@dataclass(frozen=True)
class FileEntry:
	path: Path
	directory: bool
	size: int
	modified: float


def scan_directory(path: str | Path, patterns: Sequence[str], show_hidden: bool) -> list[FileEntry]:
	"""Read filesystem metadata off the Tk thread; never touch GUI objects.

	Parameters
	----------
	path : str or pathlib.Path
		Filesystem path used by this operation.
	patterns : sequence of str
		Filename glob patterns accepted by the current file-type filter.
	show_hidden : bool
		Include dot-prefixed entries in the directory listing.

	Returns
	-------
	list of FileEntry
		Directory entry metadata filtered for the requested view.
	"""
	entries = []
	with os.scandir(path) as listing:
		for entry in listing:
			try:
				info = entry.stat()
				directory = entry.is_dir()
				if not show_hidden and (entry.name.startswith(".") or getattr(info, "st_file_attributes", 0) & 2):
					continue
				if directory or any(fnmatch.fnmatchcase(entry.name.casefold(), pattern.casefold()) for pattern in patterns):
					entries.append(FileEntry(Path(entry.path), directory, info.st_size, info.st_mtime))
			except OSError:
				continue  # Deleted/inaccessible entries must not break the listing.
	return entries


def format_size(size: float) -> str:
	"""Format the size.

	Parameters
	----------
	size : float
		Requested size of the value or rendered resource.

	Returns
	-------
	str
		Text produced by the requested lookup, conversion or formatting.
	"""
	for suffix in ("B", "KB", "MB", "GB", "TB"):
		if size < 1024 or suffix == "TB":
			return f"{size:,} B" if suffix == "B" else f"{size:.1f} {suffix}"
		size /= 1024
	raise AssertionError("Unreachable size suffix.")


class FileDialog(tk.Toplevel):
	"""Places, directory details, path navigation, and explicit filename controls.

	Parameters
	----------
	parent : tkinter.Misc
		Window owning this modal file chooser.
	save : bool, optional
		Require an existing file when false; confirm replacement when true.
	directory : bool, optional
		Select a directory instead of an ordinary document file. Defaults
		to ``False``.
	multiple : bool, optional
		Allow selecting several files in open mode. Defaults to False.
	title : str, optional
		Heading or window title to display.
	initialdir : str or pathlib.Path, optional
		Initial directory, normally the current document directory.
	initialfile : str, optional
		Filename initially shown in the chooser entry. Defaults to ``''``.
	filetypes : sequence of (str, str), optional
		Human-readable names and whitespace-separated filename glob
		patterns.
	defaultextension : str, optional
		Extension appended to a saved filename when it has no extension.
		Defaults to ``''``.
	"""
	shortcut_context = "file"

	last_directory = None

	def __init__(self, parent: tk.Misc, *, save: bool=False, directory: bool=False, multiple: bool=False, title: str | None=None, initialdir: str | Path | None=None, initialfile: str="", filetypes: Sequence[tuple[str, str]] | None=None, defaultextension: str="") -> None:
		"""Initialize the file dialog.

		Parameters
		----------
		parent : tk.Misc
			Parent widget or controller that owns the created resource.
		save : bool, optional
			Whether the file picker selects an export destination.
		directory : bool, optional
			Directory used to resolve or store the operation files.
		multiple : bool, optional
			Whether to enable multiple for this operation.
		title : str | None, optional
			Title shown for the dialog, document or navigation item.
		initialdir : str | Path | None, optional
			Initialdir used by this operation.
		initialfile : str, optional
			Initialfile used by this operation.
		filetypes : Sequence[tuple[str, str]] | None, optional
			Filetypes used by this operation.
		defaultextension : str, optional
			Defaultextension used by this operation.
		"""
		super().__init__(parent)
		from tyx.ui.themes.surfaces import register_surface
		register_surface(self)
		self.withdraw()
		self.transient(parent.winfo_toplevel())
		self.title(title or ("Save document" if save else "Open document"))
		self.geometry("820x510")
		self.minsize(620, 380)
		self.save_mode = save
		self.directory_mode = directory
		self.multiple=multiple and not save and not directory;self.selected_paths: tuple[str,...]=()
		try:self.initial_directory = dialog_path(initialdir) if initialdir else None
		except (OSError,ValueError,RuntimeError):self.initial_directory = None
		self.extension = defaultextension
		self.result = ""
		self.directory = None
		self.history, self.history_index = [], -1
		self.entries = {}
		self.sort_column, self.sort_reverse = "name", False
		self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="file-list")
		self.future, self.poll_id = None, None
		self.places_future = self.places_poll_id = None
		self.place_signature = None
		self.busy = False
		self.filetypes = filetypes or [("All files", "*")]
		self.path_text = tk.StringVar(master=self)
		self.filename = tk.StringVar(master=self, value=initialfile)
		self.show_hidden = tk.BooleanVar(master=self, value=False)
		self.filter_labels = [f"{name} ({' '.join(pattern) if not isinstance(pattern, str) else pattern})" for name, pattern in self.filetypes]
		self.filter_text = tk.StringVar(master=self, value=self.filter_labels[0])
		self.status = tk.StringVar(master=self, value="")
		self.icons = self.make_icons()
		self.setup_widgets()
		self.protocol("WM_DELETE_WINDOW", self.cancel)
		self.bind("<Escape>", self.cancel)
		self.bind("<Alt-Left>", lambda e: self.back())
		self.bind("<Alt-Right>", lambda e: self.forward())
		self.bind("<Alt-Up>", lambda e: self.up())
		self.bind("<Control-l>", self.focus_path)
		self.bind("<F5>", lambda e: self.refresh())
		try:
			initial = dialog_path(self.initial_directory or self.last_directory or Path.cwd())
			if not initial.is_dir():initial = Path.home()
		except (OSError,ValueError,RuntimeError):initial = Path.home()
		self.navigate(initial)

	def make_icons(self) -> dict[str, PIL.ImageTk.PhotoImage|tk.PhotoImage]:
		"""Make icons.

		Returns
		-------
		dict[str, PIL.ImageTk.PhotoImage | tk.PhotoImage]
			Mapping containing the requested or normalized values.
		"""
		icons: dict[str, PIL.ImageTk.PhotoImage | tk.PhotoImage] = {}
		for name in ("folder", "file"):
			image = tk.PhotoImage(master=self, width=18, height=18)
			if name == "folder":
				image.put("#9e762a", to=(1, 5, 17, 16))
				image.put("#e3b750", to=(2, 3, 8, 6))
				image.put("#f4d57c", to=(2, 6, 16, 15))
			else:
				image.put("#7a8791", to=(4, 2, 15, 17))
				image.put("#ffffff", to=(5, 3, 14, 16))
				for y in (7, 10, 13):
					image.put("#a3aeb6", to=(7, y, 12, y+1))
			icons[name] = image
		icons.update(file_navigation_icons(self))
		return icons

	def navigation_image(self, name: str) -> tuple[PIL.ImageTk.PhotoImage | tk.PhotoImage, str, PIL.ImageTk.PhotoImage | tk.PhotoImage]:
		"""Return the navigation image for the file dialog.

		Parameters
		----------
		name : str
			Name of the requested item, field or resource.

		Returns
		-------
		tuple[PIL.ImageTk.PhotoImage | tk.PhotoImage, str, PIL.ImageTk.PhotoImage | tk.PhotoImage]
			The navigation image for the file dialog.
		"""
		return (self.icons[name], "disabled", self.icons[name + "_disabled"])

	def setup_widgets(self) -> None:
		"""Return the setup widgets for the file dialog."""
		outer = ttk.Frame(self, padding=6)
		outer.pack(fill="both", expand=True)
		navigation = ttk.Frame(outer)
		navigation.pack(fill="x", pady=(0, 4))
		self.back_button = IconButton(navigation, text="Back", image=self.navigation_image("back"), compound="left", width=0, command=self.back)
		self.forward_button = IconButton(navigation, text="Forward", image=self.navigation_image("forward"), compound="left", width=0, command=self.forward)
		for button, tip in ((self.back_button, "Back · Alt+Left"), (self.forward_button, "Forward · Alt+Right")):
			button.pack(side="left", padx=(0, 2))
			Tooltip(button, tip)
		for text, tip, command in (("Up", "Parent folder · Alt+Up", self.up), ("Refresh", "Refresh · F5", self.refresh), ("New folder", "Create a folder", self.new_folder)):
			name = text.lower().replace(" ", "_")
			button = IconButton(navigation, text=text, image=self.navigation_image(name), compound="left", width=0, command=command)
			button.pack(side="left", padx=(0, 2))
			Tooltip(button, tip)
		ttk.Checkbutton(navigation, text="Hidden files", variable=self.show_hidden, command=self.refresh).pack(side="right")
		location = ttk.Frame(outer)
		location.pack(fill="x", pady=(0, 5))
		ttk.Label(location, text="Look in:").pack(side="left", padx=(0, 5))
		self.path_entry = ttk.Entry(location, textvariable=self.path_text)
		self.path_entry.pack(side="left", fill="x", expand=True)
		self.path_entry.bind("<Return>", self.enter_path)
		IconButton(location, text="Go", image=self.navigation_image("go"), compound="left", width=0, command=self.enter_path).pack(side="left", padx=(4, 0))
		middle = ttk.Panedwindow(outer, orient="horizontal")
		middle.pack(fill="both", expand=True)
		places_frame = ttk.Frame(middle)
		middle.add(places_frame, weight=0)
		ttk.Label(places_frame, text="Places").pack(anchor="w", pady=(0, 3))
		self.places = ttk.Treeview(places_frame, show="tree", selectmode="browse", height=8)
		self.places.column("#0", width=135, minwidth=90)
		self.places.pack(side="left",fill="both", expand=True)
		places_bar=ttk.Scrollbar(places_frame,command=self.places.yview)
		places_bar.pack(side="right",fill="y")
		self.places.configure(yscrollcommand=places_bar.set)
		locations = [("Home", Path.home()), ("Desktop", Path.home()/"Desktop"), ("Documents", Path.home()/"Documents"), ("Downloads", Path.home()/"Downloads")]
		if self.initial_directory is not None:
			locations.insert(0, ("Document folder", self.initial_directory))
		if os.name == "nt":
			locations.extend((f"Drive {letter}:", Path(f"{letter}:/")) for letter in string.ascii_uppercase if Path(f"{letter}:/").is_dir())
		else:
			locations.append(("File system", Path("/")))
		self.default_places = [(label,path) for label,path in locations if path.is_dir()]
		self.place_paths = {}
		self.populate_places([])
		self.refresh_places()
		self.places.bind("<<TreeviewSelect>>", self.choose_place)
		files_frame = ttk.Frame(middle, padding=(5, 0, 0, 0))
		middle.add(files_frame, weight=1)
		self.tree = ttk.Treeview(files_frame, columns=("size", "type", "modified"), selectmode="extended" if self.multiple else "browse")
		for column, title, width in (("#0", "Name", 280), ("size", "Size", 75), ("type", "Type", 100), ("modified", "Modified", 140)):
			key = "name" if column == "#0" else column
			self.tree.heading(column, text=title, command=lambda c=key: self.sort(c))
			self.tree.column(column, width=width, minwidth=55, stretch=column=="#0", anchor="e" if column=="size" else "w")
		bar = ttk.Scrollbar(files_frame, command=self.tree.yview)
		xbar = ttk.Scrollbar(files_frame, orient="horizontal", command=self.tree.xview)
		self.tree.configure(yscrollcommand=bar.set, xscrollcommand=xbar.set)
		bar.pack(side="right", fill="y")
		xbar.pack(side="bottom", fill="x")
		self.tree.pack(fill="both", expand=True)
		self.tree.bind("<<TreeviewSelect>>", self.select_file)
		self.tree.bind("<Double-1>", self.activate)
		self.tree.bind("<Return>", self.activate)
		self.tree.bind("<BackSpace>", lambda e: self.up())
		ttk.Label(outer, textvariable=self.status, anchor="w").pack(fill="x", pady=(3, 3))
		bottom = ttk.Frame(outer)
		bottom.pack(fill="x")
		bottom.columnconfigure(1, weight=1)
		ttk.Label(bottom, text="Folder:" if self.directory_mode else "File name:").grid(row=0, column=0, sticky="w", padx=(0, 5), pady=2)
		self.name_entry = ttk.Entry(bottom, textvariable=self.filename)
		self.name_entry.grid(row=0, column=1, sticky="ew", pady=2)
		self.name_entry.bind("<Return>", self.accept)
		self.name_entry.bind("<FocusIn>", lambda e: self.tree.selection_remove(*self.tree.selection()))
		self.primary = IconButton(bottom, text="Select folder" if self.directory_mode else "Save" if self.save_mode else "Open", command=self.accept, width=10)
		self.primary.grid(row=0, column=2, padx=(6, 0), pady=2)
		ttk.Label(bottom, text="Files of type:").grid(row=1, column=0, sticky="w", padx=(0, 5), pady=2)
		self.filter = ttk.Combobox(bottom, textvariable=self.filter_text, values=self.filter_labels, state="readonly")
		self.filter.grid(row=1, column=1, sticky="ew", pady=2)
		self.filter.bind("<<ComboboxSelected>>", lambda e: self.refresh())
		IconButton(bottom, text="Cancel", command=self.cancel, width=10).grid(row=1, column=2, padx=(6, 0), pady=2)

	def refresh_places(self) -> None:
		"""Refresh the places."""
		if self.places_poll_id is not None:self.after_cancel(self.places_poll_id)
		if self.places_future is not None:self.places_future.cancel()
		self.places_future=self.pool.submit(read_places)
		self.places_poll_id=self.after(20,self.poll_places)

	def poll_places(self) -> None:
		"""Poll the places."""
		self.places_poll_id=None
		if not self.places_future.done():
			self.places_poll_id=self.after(20,self.poll_places);return
		try:locations=self.places_future.result()
		except (OSError,ValueError):locations=[]
		self.places_future=None
		self.populate_places(locations)

	def populate_places(self,favorites: list[Any]) -> None:
		"""Populate the places.

		Parameters
		----------
		favorites : list[object]
			Favorites used by this operation.
		"""
		locations=[];seen=set()
		for label,path in list(favorites)+self.default_places:
			key=os.path.normcase(os.path.abspath(path))
			if key not in seen:seen.add(key);locations.append((label,path))
		signature=tuple(locations)
		if signature==self.place_signature:return
		self.place_signature=signature
		# Reuse rows, keeping selection and avoiding a navigation event on refresh.
		old={os.path.normcase(os.path.abspath(path)):row for row,path in self.place_paths.items()}
		paths={}
		for label,path in locations:
			row=old.pop(os.path.normcase(os.path.abspath(path)),None)
			if row is None:row=self.places.insert('', 'end',text=label,image=self.icons['folder'])
			else:
				if self.places.item(row,'text')!=label:self.places.item(row,text=label)
				self.places.move(row,'','end')
			paths[row]=path
		for row in old.values():self.places.delete(row)
		self.place_paths=paths

	def patterns(self) -> list[str]:
		"""Return the patterns for the file dialog.

		Returns
		-------
		list[str]
			The patterns for the file dialog.
		"""
		pattern = self.filetypes[self.filter.current()][1]
		return pattern.split() if isinstance(pattern, str) else list(pattern)

	def navigate(self, path: pathlib.Path, history_index: None=None) -> str:
		"""Navigate the file dialog.

		Parameters
		----------
		path : pathlib.Path
			Filesystem path of the file or directory being processed.
		history_index : None, optional
			History index used by this operation.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		try:path = dialog_path(path, self.directory)
		except (OSError,ValueError,RuntimeError) as error:
			self.status.set(f'Cannot open folder: {error}');return 'break'
		if self.poll_id:
			self.after_cancel(self.poll_id)
		if self.future is not None:self.future.cancel()
		self.pending_path, self.pending_history_index = path, history_index
		self.busy = True
		self.primary.state(["disabled"])
		self.status.set(f"Reading {path}…")
		self.future = self.pool.submit(scan_directory, path, self.patterns(), self.show_hidden.get())
		self.poll_id = self.after(20, self.poll)
		return "break"

	def poll(self) -> None:
		"""Collect completed file dialog work and dispatch pending results."""
		self.poll_id = None
		if not self.future.done():
			self.poll_id = self.after(20, self.poll)
			return
		self.busy = False
		self.primary.state(["!disabled"])
		try:
			listing = self.future.result()
		except (OSError, ValueError) as error:
			self.status.set(f"Cannot read folder: {getattr(error, 'strerror', None) or error}")
			if self.directory:
				self.path_text.set(str(self.directory))
			return
		self.directory = self.pending_path
		FileDialog.last_directory = self.directory
		self.path_text.set(str(self.directory))
		if self.pending_history_index is not None:
			self.history_index = self.pending_history_index
		elif self.history_index < 0 or self.history[self.history_index] != self.directory:
			self.history = self.history[:self.history_index+1] + [self.directory]
			self.history_index = len(self.history)-1
		self.back_button.state(["!disabled"] if self.history_index > 0 else ["disabled"])
		self.forward_button.state(["!disabled"] if self.history_index+1 < len(self.history) else ["disabled"])
		self.entries = {str(i): entry for i, entry in enumerate(listing)}
		self.populate()

	def populate(self) -> None:
		"""Populate the file dialog."""
		self.tree.delete(*self.tree.get_children())
		for column, title in (("name", "Name"), ("size", "Size"), ("type", "Type"), ("modified", "Modified")):
			self.tree.heading("#0" if column=="name" else column, text=title + (" ↓" if self.sort_reverse else " ↑") if column==self.sort_column else title)
		def key(item: tuple[str, FileEntry]) -> tuple[int, float, str]:
			"""Return the key for the populate.

			Parameters
			----------
			item : tuple[str, FileEntry]
				Individual value or widget item being processed.

			Returns
			-------
			tuple[int, float, str]
				The key for the populate.
			"""
			entry = item[1]
			if self.sort_column == 'size': return entry.size, 0.0, ''
			if self.sort_column == 'modified': return 0, entry.modified, ''
			text = entry.path.suffix.casefold() if self.sort_column == 'type' else entry.path.name.casefold()
			return 0, 0.0, text
		ordered = []
		for directory in (True, False):
			ordered.extend(sorted(((row, entry) for row, entry in self.entries.items() if entry.directory == directory), key=key, reverse=self.sort_reverse))
		for row, entry in ordered:
			kind = "Folder" if entry.directory else (entry.path.suffix[1:].upper() + " file" if entry.path.suffix else "File")
			self.tree.insert("", "end", iid=row, text=entry.path.name, image=self.icons["folder" if entry.directory else "file"], values=("" if entry.directory else format_size(entry.size), kind, format_modified(entry.modified)))
		self.status.set(f"{sum(entry.directory for entry in self.entries.values())} folders, {sum(not entry.directory for entry in self.entries.values())} files")

	def sort(self, column: str) -> None:
		"""Sort the file dialog.

		Parameters
		----------
		column : str
			Column index or identifier used by the layout.
		"""
		self.sort_reverse = not self.sort_reverse if self.sort_column == column else False
		self.sort_column = column
		self.populate()

	def selected(self) -> FileEntry | None:
		"""Return the selected for the file dialog.

		Returns
		-------
		FileEntry | None
			The selected for the file dialog.
		"""
		selection = self.tree.selection()
		return self.entries.get(selection[0]) if selection else None

	def select_file(self, event: tk.Event | None=None) -> None:
		"""Select the file.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		entry = self.selected()
		if entry and not entry.directory:
			self.filename.set(entry.path.name)

	def activate(self, event: tk.Event | None=None) -> str:
		"""Activate the file dialog.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		if event is not None and event.type == tk.EventType.ButtonPress and not self.tree.identify_row(event.y):
			return "break"
		entry = self.selected()
		if entry:
			if entry.directory:
				return self.navigate(entry.path)
			self.filename.set(entry.path.name)
			return self.accept()
		return "break"

	def choose_place(self, event: tk.Event | None=None) -> None:
		"""Choose the place.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		selection = self.places.selection()
		if selection:
			path=self.place_paths.get(selection[0])
			if path is not None:self.navigate(path)

	def enter_path(self, event: tk.Event | None=None) -> str:
		"""Return the enter path for the file dialog.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The enter path for the file dialog.
		"""
		return self.navigate(self.path_text.get())

	def focus_path(self, event: tk.Event | None=None) -> str:
		"""Focus the path.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.path_entry.focus_set()
		self.path_entry.selection_range(0, "end")
		return "break"

	def back(self) -> str:
		"""Return the back for the file dialog.

		Returns
		-------
		str
			The back for the file dialog.
		"""
		if self.history_index > 0:
			self.navigate(self.history[self.history_index-1], self.history_index-1)
		return "break"

	def forward(self) -> str:
		"""Return the forward for the file dialog.

		Returns
		-------
		str
			The forward for the file dialog.
		"""
		if self.history_index+1 < len(self.history):
			self.navigate(self.history[self.history_index+1], self.history_index+1)
		return "break"

	def up(self) -> str:
		"""Return the up for the file dialog.

		Returns
		-------
		str
			The up for the file dialog.
		"""
		if self.directory:
			self.navigate(self.directory.parent)
		return "break"

	def refresh(self) -> None:
		"""Refresh the file dialog from its current state."""
		self.refresh_places()
		path = self.directory or getattr(self, "pending_path", None)
		if path:
			self.navigate(path)

	def new_folder(self) -> None:
		"""Create the folder."""
		if self.directory is None or self.busy:
			return
		name = simpledialog.askstring("New folder", "Folder name:", parent=self)
		if not name:
			return
		if name in (".", "..") or any(char in name for char in ("/", "\\", "\0")):
			self.status.set("Enter a folder name without path separators.")
			return
		try:
			(self.directory / name).mkdir()
			self.refresh()
		except OSError as error:
			self.status.set(f"Cannot create folder: {error.strerror or error}")

	def accept(self, event: tk.Event | None=None) -> str:
		"""Confirm the current file dialog selection.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		try:return self.accept_path(event)
		except (OSError,ValueError,RuntimeError) as error:
			self.status.set(f'Cannot use path: {error}');return 'break'

	def accept_path(self, event: tk.Event | None=None) -> str:
		"""Return the accept path for the file dialog.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			The accept path for the file dialog.
		"""
		if self.busy or self.directory is None:
			return "break"
		if self.multiple and len(self.tree.selection())>1:
			entries=[self.entries[row] for row in self.tree.selection() if row in self.entries]
			if not entries or any(entry.directory or not entry.path.is_file() for entry in entries):
				self.status.set('Select existing files, without folders.');return 'break'
			self.selected_paths=tuple(str(entry.path) for entry in entries)
			self.result=self.selected_paths[0];self.destroy();return 'break'
		entry = self.selected()
		if self.directory_mode:
			path = entry.path if entry and entry.directory else dialog_path(self.filename.get(),self.directory) if self.filename.get() else self.directory
			if not path.is_absolute(): path = self.directory/path
			if not path.is_dir():
				self.status.set("Choose an existing directory."); return "break"
			self.result = str(path.resolve()); self.destroy(); return "break"
		if entry and entry.directory:
			return self.navigate(entry.path)
		name = self.filename.get()
		if not name:
			self.status.set("Enter a file name.")
			return "break"
		if "\0" in name:
			self.status.set("The file name contains an invalid character.")
			return "break"
		path = dialog_path(name,self.directory)
		if not path.is_absolute():
			path = self.directory / path
		if path.is_dir():
			self.filename.set("")
			return self.navigate(path)
		if self.save_mode:
			if self.extension and not path.suffix:
				path = path.with_name(path.name + self.extension)
			if path.is_dir():
				return self.navigate(path)
			if not path.parent.is_dir():
				self.status.set("The destination folder does not exist.")
				return "break"
			if (path.exists() or path.is_symlink()) and not messagebox.askyesno("Replace file?", f"{path.name} already exists.\nReplace this file?", parent=self, icon="warning", default="no"):
				return "break"
		elif not path.is_file():
			self.status.set("The selected file does not exist.")
			return "break"
		self.result = str(path)
		self.destroy()
		return "break"

	def cancel(self, event: tk.Event | None=None) -> str:
		"""Cancel the current file dialog operation.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.result = ""
		self.destroy()
		return "break"

	def show(self) -> str:
		"""Show the file dialog.

		Returns
		-------
		str
			Text produced by the requested lookup, conversion or formatting.
		"""
		self.update_idletasks()
		# A withdrawn window still reports a 1x1 actual size. Center using the
		# requested opening size, clamped to the screen, before mapping it.
		width = min(820, max(1, self.winfo_screenwidth()-40))
		height = min(510, max(1, self.winfo_screenheight()-80))
		self.minsize(min(620, width), min(380, height))
		x = self.master.winfo_rootx() + (self.master.winfo_width()-width)//2
		y = self.master.winfo_rooty() + (self.master.winfo_height()-height)//2
		x = max(0, min(x, self.winfo_screenwidth()-width))
		y = max(0, min(y, self.winfo_screenheight()-height))
		self.geometry(f"{width}x{height}+{x}+{y}")
		previous_grab = self.grab_current()
		self.deiconify()
		self.wait_visibility()
		self.grab_set()
		self.name_entry.focus_set()
		self.name_entry.selection_range(0, "end")
		self.wait_window()
		if previous_grab is not None and previous_grab.winfo_exists():
			previous_grab.grab_set()
		return self.result

	def destroy(self) -> None:
		"""Destroy the file dialog and release its resources."""
		if self.places_poll_id is not None:
			self.after_cancel(self.places_poll_id);self.places_poll_id=None
		if self.places_future is not None:self.places_future.cancel();self.places_future=None
		if self.poll_id:
			self.after_cancel(self.poll_id)
			self.poll_id = None
		self.pool.shutdown(wait=False, cancel_futures=True)
		super().destroy()
		self.icons.clear()
		self.path_text = self.filename = self.show_hidden = self.filter_text = self.status = None


def askopenfilename(*, parent: tk.Misc, **options: Any) -> str:
	"""Return the askopenfilename for the files.

	Parameters
	----------
	parent : tk.Misc
		Parent widget or controller that owns the created resource.
	**options : dict, optional
		Additional keyword options supplied to the underlying operation.

	Returns
	-------
	str
		The askopenfilename for the files.
	"""
	return FileDialog(parent, **options).show()


def asksaveasfilename(*, parent: tk.Misc, **options: Any) -> str:
	"""Return the asksaveasfilename for the files.

	Parameters
	----------
	parent : tk.Misc
		Parent widget or controller that owns the created resource.
	**options : dict, optional
		Additional keyword options supplied to the underlying operation.

	Returns
	-------
	str
		The asksaveasfilename for the files.
	"""
	return FileDialog(parent, save=True, **options).show()


def askdirectory(*,parent: tk.Misc,**options: Any) -> str:
	"""Return the askdirectory for the files.

	Parameters
	----------
	parent : tk.Misc
		Parent widget or controller that owns the created resource.
	**options : dict, optional
		Additional keyword options supplied to the underlying operation.

	Returns
	-------
	str
		The askdirectory for the files.
	"""
	return FileDialog(parent,directory=True,**options).show()


def askopenfilenames(*, parent: tk.Misc, **options: Any) -> tuple[str,...]:
	"""Select one or more existing files with the shared native-style chooser.

	Parameters
	----------
	parent : tkinter.Misc
		Owning application or modal dialog.
	**options : object
		FileDialog options such as title, initial directory and filters.

	Returns
	-------
	tuple of str
		Selected filenames, or an empty tuple after cancellation.
	"""
	dialog=FileDialog(parent,multiple=True,**options);result=dialog.show()
	return dialog.selected_paths or ((result,) if result else ())
