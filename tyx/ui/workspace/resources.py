"""GUI resources shared by the panes of a document."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from PIL import ImageTk
	from tkinter import font, ttk
	from tyx.ui.dialogs.external import ExternalReview


@dataclass
class DocumentPresentation:
	fonts: dict[str, font.Font] = field(default_factory=dict)
	identity_color: str = ''
	identity_photo: ImageTk.PhotoImage | None = None
	frame: ttk.Frame | None = None
	review_window: ExternalReview | None = None
