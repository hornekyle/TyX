"""On-demand reading-level report with formulas and counting assumptions."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.app


import tkinter as tk
from tkinter import ttk
from tyx.ui.dialogs.prompts import ModalDialog
from tyx.ui.icons import IconButton
from tyx.core.readability import METRICS, prose_text, reading_counts, reading_scores, ease_description
from tyx.ui.themes.surfaces import register_surface
from tyx.ui.markdown.basic import MarkdownRenderer


class ReadingLevelDialog(ModalDialog):
	"""Show four English metrics for the active document's current literal prose.

	Parameters
	----------
	app : Application or ComponentController
		Application or fragment controller providing document and UI
		services.
	"""

	def __init__(self, app: tyx.ui.app.Application) -> None:
		"""Initialize the reading level dialog.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		super().__init__(app, 'Reading level')
		document = app.document
		self.counts = reading_counts(prose_text(document))
		self.scores = reading_scores(self.counts)
		name = document.path.name if document.path else 'Untitled.typ'
		ttk.Label(self.content,text=name,wraplength=700).pack(anchor='w')
		counts = self.counts
		ttk.Label(self.content,text=f'{counts.words:,} words · {counts.sentences:,} sentences · {counts.syllables:,} estimated syllables\n{counts.letters:,} letters · {counts.characters:,} letters/digits',justify='left').pack(anchor='w',pady=6)
		self.tree = ttk.Treeview(self.content,columns=('score','scale'),show='tree headings',height=4,selectmode='browse')
		self.tree.heading('#0',text='Metric');self.tree.column('#0',width=280)
		self.tree.heading('score',text='Score');self.tree.column('score',width=85,anchor='e',stretch=False)
		self.tree.heading('scale',text='Interpretation');self.tree.column('scale',width=210)
		self.tree.pack(fill='x')
		for key,title,*_ in METRICS:
			value = self.scores[key]
			scale = 'No prose to assess' if value is None else ease_description(value) if key=='flesch_ease' else 'U.S. grade level (approx.)'
			self.tree.insert('','end',iid=key,text=title,values=('N/A' if value is None else f'{value:.1f}',scale))
		frame = ttk.LabelFrame(self.content,text='How the metrics are calculated',padding=6)
		frame.pack(fill='both',expand=True,pady=8)
		self.explanation = tk.Text(frame,width=82,height=15,wrap='word',font='TkTextFont',borderwidth=0,highlightthickness=0)
		register_surface(self.explanation,'field')
		self.explanation.pack(side='left',fill='both',expand=True)
		bar = ttk.Scrollbar(frame,command=self.explanation.yview);bar.pack(side='right',fill='y')
		self.explanation.configure(yscrollcommand=bar.set)
		parts = ['## Counts used in the formulas\n\n- `W` — words\n- `S` — sentences\n- `Y` — estimated syllables\n- `L` — letters\n- `C` — letters and digits\n\nSpaces, punctuation and hyphens are excluded.']
		parts += [f'## {title}\n\n`{formula}`\n\n{summary}' for _,title,formula,summary in METRICS]
		parts.append('## Counting assumptions\n\n**Sentences.** Sentence splitting ignores common abbreviations, initials and decimal points. A remaining prose fragment at a paragraph, heading, caption, body or list boundary counts as a sentence.\n\n**Syllables.** Syllables use vowel groups and spelling rules, with common exceptions; hyphenated parts are counted separately and numeric tokens count as one syllable.')
		self.renderer=MarkdownRenderer(self.explanation)
		self.renderer.render('\n\n'.join(parts));self.explanation.configure(state='disabled')
		notes = ['English estimates only. Scores reflect word/sentence length, not subject knowledge or actual comprehension. Grade estimates can fall below 1 or above 12; Reading Ease can fall outside 0–100.',
			'Current file only: includes and generated text are not expanded. Literal headings, captions and bodies are included; code, equations, comments, raw text, labels and references are excluded.']
		if not counts.words: notes.insert(0,'No indexed prose was found; add prose to calculate reading levels.')
		elif counts.words<100: notes.insert(0,'Short sample (fewer than 100 words): treat these scores cautiously.')
		if any(view.draft is not None for view in app.active_tab.views): notes.append('Apply pending component edits to include them.')
		self.notes = ttk.Label(self.content,text='\n'.join(notes),wraplength=700,justify='left')
		self.notes.pack(fill='x')
		self.initial_focus = IconButton(self.actions,text='Close',command=self.cancel)
		self.initial_focus.pack(side='right')

	def accept(self) -> None:
		"""Close the report without changing source or document state."""
		self.cancel()
