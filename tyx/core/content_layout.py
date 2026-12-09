"""Reversible presentation indentation for editable Typst content fields."""
from __future__ import annotations


from difflib import SequenceMatcher
from os.path import commonprefix
import re


class ContentLayout:
	"""Hide a content block's outer margin while preserving its source layout.

	Parameters
	----------
	source : str
		The exact text between a caption/body pair of square brackets.
	"""

	def __init__(self, source: str) -> None:
		"""Record removable field indentation for lossless display and serialization.

		Parameters
		----------
		source : str
			Source text or source resource consumed by the operation.
		"""
		self.original = source
		opening = re.match(r"[ \t]*\n", source)
		self.prefix = opening.group() if opening else ""
		core = source[len(self.prefix):]
		closing = re.search(r"\n[ \t]*$", core)
		self.suffix = closing.group() if closing else ""
		if closing:
			core = core[:closing.start()]
		self.lines = core.split("\n")
		margins = [line[:len(line)-len(line.lstrip(" \t"))] for line in self.lines if line.strip()]
		# A block may begin inline, with only its continuation lines indented.
		if not self.prefix and self.lines[0].strip() and not self.lines[0].startswith((" ", "\t")):
			margins = [line[:len(line)-len(line.lstrip(" \t"))] for line in self.lines[1:] if line.strip()]
		self.margin = commonprefix(margins) if margins else (core if not core.strip() and "\n" not in core else "")
		self.removed = [self.margin if line.startswith(self.margin) else "" for line in self.lines]
		self.display_lines = [line[len(margin):] if line.strip() else "" for line, margin in zip(self.lines, self.removed)]
		self.text = "\n".join(self.display_lines)

	def display_offset(self, source_offset: int) -> int:
		"""Map an original field offset into its indentation-free display.

		Parameters
		----------
		source_offset : int
			Python character offset in the original, indented field.

		Returns
		-------
		int
			Corresponding character offset in the indentation-free display
			text.
		"""
		remaining = max(0, source_offset-len(self.prefix))
		display = 0
		for line, shown in zip(self.lines, self.display_lines):
			if remaining <= len(line):
				removed = len(line)-len(shown)
				return min(len(self.text), display+max(0, remaining-removed))
			remaining -= len(line)+1
			display += len(shown)+1
		return len(self.text)

	def serialize(self, text: str) -> str:
		"""Restore the outer margin, retaining every unchanged source line exactly.

		Parameters
		----------
		text : str
			Text to inspect or transform, without changing the caller's buffer.

		Returns
		-------
		str
			Field source with its original outer indentation restored.
		"""
		if text == self.text:
			return self.original
		new_lines = text.split("\n")
		result = []
		for kind, a, b, c, d in SequenceMatcher(None, self.display_lines, new_lines, autojunk=False).get_opcodes():
			if kind == "equal":
				result.extend(self.lines[a:b])
			else:
				for i in range(c, d):
					margin = self.removed[0] if i == 0 else self.margin
					result.append(margin + new_lines[i])
		return self.prefix + "\n".join(result) + self.suffix
