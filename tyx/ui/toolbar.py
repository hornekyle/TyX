"""Small code-drawn toolbar icons and Tk tooltips; no external icon fonts."""
from __future__ import annotations
from typing import TYPE_CHECKING


import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageOps, ImageTk
from tyx.ui.chrome_icons import static_photo


def file_navigation_icons(master: tk.Misc) -> dict[str, ImageTk.PhotoImage]:
	"""Draw compact classic file-navigation icons, including disabled variants.

	Parameters
	----------
	master : tkinter.Misc
		Parent widget in the same Tcl interpreter.

	Returns
	-------
	dict of str to PIL.ImageTk.PhotoImage
		Navigation icons, including disabled variants, retained by the
		caller.
	"""
	icons = {}
	for name in ("back", "forward", "up", "refresh", "new_folder", "go"):
		image = Image.new("RGBA", (80, 80))
		draw = ImageDraw.Draw(image)
		ink, blue, green = "#284a63", "#80b2d2", "#6fa868"
		if name in ("back", "forward", "go"):
			points = [(10, 40), (37, 14), (37, 29), (69, 29), (69, 51), (37, 51), (37, 66)]
			if name != "back":
				points = [(80-x, y) for x, y in points]
			draw.polygon(points, fill=green if name=="go" else blue, outline=ink, width=4)
		elif name == "up":
			draw.polygon([(40, 9), (13, 37), (29, 37), (29, 69), (51, 69), (51, 37), (67, 37)], fill=blue, outline=ink, width=4)
		elif name == "refresh":
			draw.arc((12, 12, 68, 68), start=40, end=300, fill=ink, width=12)
			draw.arc((12, 12, 68, 68), start=40, end=300, fill=green, width=7)
			draw.polygon([(56, 5), (71, 27), (46, 23)], fill=green, outline=ink, width=3)
		else:
			draw.polygon([(8, 24), (8, 66), (69, 66), (69, 28), (37, 28), (31, 18), (8, 18)], fill="#e8bb59", outline=ink, width=4)
			draw.polygon([(8, 66), (17, 34), (73, 34), (65, 66)], fill="#f7d77d", outline=ink, width=4)
			draw.line((60, 6, 60, 29), fill=ink, width=11)
			draw.line((48, 17, 72, 17), fill=ink, width=11)
			draw.line((60, 7, 60, 28), fill=green, width=6)
			draw.line((49, 17, 71, 17), fill=green, width=6)
		image = image.resize((20, 20), Image.Resampling.LANCZOS)
		icons[name] = ImageTk.PhotoImage(image, master=master)
		disabled = ImageOps.grayscale(image).convert("RGBA")
		disabled.putalpha(image.getchannel("A").point(lambda value: value//2))
		icons[name + "_disabled"] = ImageTk.PhotoImage(disabled, master=master)
	return icons


TOOLBAR_ACTIONS = ("Open", "Save", "Equation", "Figure", "Inline command", "Reference", "Build", "Source view", "Spell check")


def draw_toolbar_icon(name: str) -> Image.Image:
	"""Rasterize an original 24-pixel toolbar icon."""
	image = Image.new("RGBA", (96, 96))
	draw = ImageDraw.Draw(image)
	ink = "#284a63"
	if name == "Open":
		draw.polygon([(12, 28), (12, 76), (80, 76), (80, 32), (44, 32), (36, 20), (12, 20)], fill="#e8bb59", outline=ink, width=5)
		draw.polygon([(12, 76), (24, 40), (88, 40), (76, 76)], fill="#f7d77d", outline=ink, width=5)
	elif name == "Save":
		draw.polygon([(16, 12), (70, 12), (82, 24), (82, 84), (16, 84)], fill="#82aec9", outline=ink, width=5)
		draw.rectangle((30, 12, 64, 36), fill="#f9fafb", outline=ink, width=4)
		draw.rectangle((28, 52, 68, 84), fill="#f9fafb", outline=ink, width=4)
		draw.line((38, 64, 60, 64), fill=ink, width=4)
	elif name == "Spell check":
		draw.text((18, 10), "ABC", fill=ink, stroke_width=1)
		draw.line([(18,50),(35,68),(76,25)], fill="#368145", width=9)
	elif name == "Build":
		draw.polygon([(28, 15), (82, 48), (28, 81)], fill="#6fa868", outline=ink, width=5)
	elif name == "Equation":
		draw.line([(72, 22), (28, 22), (50, 48), (28, 76), (72, 76)], fill=ink, width=7, joint="curve")
		draw.line((70, 19, 70, 31), fill=ink, width=5)
		draw.line((70, 67, 70, 79), fill=ink, width=5)
	elif name == "Figure":
		draw.rectangle((12, 16, 84, 80), outline=ink, width=6)
		draw.ellipse((55, 26, 71, 42), fill="#e8bb59", outline=ink, width=3)
		draw.line([(18, 70), (37, 44), (54, 64), (65, 51), (78, 70)], fill=ink, width=5)
	elif name == "Inline command":
		draw.line([(30,20),(15,20),(15,70),(30,70)],fill=ink,width=6)
		draw.line([(60,20),(75,20),(75,70),(60,70)],fill=ink,width=6)
		draw.line((34,45,57,45),fill='#368145',width=6)
		draw.line((45,33,45,57),fill='#368145',width=6)
		draw.polygon([(65,79),(85,79),(75,89)],fill=ink)
	elif name == "Reference":
		draw.rounded_rectangle((12, 36, 56, 66), radius=14, outline=ink, width=7)
		draw.rounded_rectangle((40, 24, 84, 54), radius=14, outline=ink, width=7)
		draw.line((36, 52, 62, 40), fill=ink, width=7)
	else:
		draw.line([(30, 26), (12, 48), (30, 70)], fill=ink, width=7)
		draw.line([(66, 26), (84, 48), (66, 70)], fill=ink, width=7)
		draw.line((55, 18, 41, 78), fill=ink, width=7)
	return image.resize((24,24),Image.Resampling.LANCZOS)


class ToolbarIcons(dict[str,tk.PhotoImage]):
	"""Interpreter-local cache that loads only the icons actually displayed."""

	def __init__(self, master: tk.Misc) -> None:
		super().__init__()
		self.master=master

	def __missing__(self, name: str) -> tk.PhotoImage:
		if name not in TOOLBAR_ACTIONS:raise KeyError(name)
		photo=self[name]=static_photo(self.master,'toolbar',name,draw_toolbar_icon)
		return photo


def toolbar_icons(master: tk.Misc) -> ToolbarIcons:
	"""Return an initially empty cache of matching toolbar icons."""
	return ToolbarIcons(master)


class Tooltip:
	"""Identify toolbar actions when only icons are displayed.

	Parameters
	----------
	widget : tkinter.Widget
		Widget whose appearance, geometry or bindings are updated.
	text : str
		Short description shown when the pointer rests over the widget.
	"""

	def __init__(self, widget: tk.Widget, text: str) -> None:
		"""Initialize the tooltip.

		Parameters
		----------
		widget : tk.Widget
			Widget to configure, inspect or associate with the operation.
		text : str
			Text to inspect, display or transform.
		"""
		self.widget, self.text = widget, text
		self.timer = None
		self.window = None
		widget.bind("<Enter>", self.schedule, add=True)
		widget.bind("<Leave>", self.hide, add=True)
		widget.bind("<ButtonPress>", self.hide, add=True)
		widget.bind("<Destroy>", self.hide, add=True)
		widget.bind("<Unmap>", self.hide, add=True)

	def schedule(self, event: tk.Event | None=None) -> None:
		"""Schedule deferred tooltip work without duplicating its timer.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		self.hide()
		self.timer = self.widget.after(500, self.show)

	def show(self) -> None:
		"""Show the tooltip."""
		self.timer = None
		self.window = tk.Toplevel(self.widget)
		self.window.overrideredirect(True)
		self.window.geometry(f"+{self.widget.winfo_rootx()}+{self.widget.winfo_rooty() + self.widget.winfo_height() + 4}")
		ttk.Label(self.window, text=self.text, padding=5, relief="solid").pack()

	def hide(self, event: tk.Event | None=None) -> None:
		"""Hide the tooltip.

		Parameters
		----------
		event : tk.Event | None, optional
			Event that triggered this handler; omitted for a direct call.
		"""
		if self.timer:
			self.widget.after_cancel(self.timer)
			self.timer = None
		if self.window is not None:
			self.window.destroy()
			self.window = None
