"""On-demand document statistics report."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import tyx.ui.app


from tkinter import ttk
from tyx.ui.dialogs.prompts import ModalDialog
from tyx.ui.icons import IconButton
from tyx.core.statistics import document_statistics


class StatisticsDialog(ModalDialog):
	def __init__(self, app: tyx.ui.app.Application) -> None:
		"""Initialize the statistics dialog.

		Parameters
		----------
		app : tyx.ui.app.Application
			Application or editor controller that owns the operation.
		"""
		super().__init__(app, 'Document statistics')
		document = app.document
		self.counts = document_statistics(document)
		ttk.Label(self.content, text=document.path.name if document.path else 'Untitled.typ', wraplength=540).pack(anchor='w', pady=(0, 6))
		body = ttk.Frame(self.content)
		body.pack(fill='both', expand=True)
		self.tree = ttk.Treeview(body, columns=('count',), show='tree headings', height=min(15, 8 + len(self.counts['inline_commands'])))
		self.tree.heading('#0', text='Statistic')
		self.tree.heading('count', text='Count')
		self.tree.column('#0', width=320)
		self.tree.column('count', width=100, anchor='e', stretch=False)
		self.tree.pack(side='left', fill='both', expand=True)
		scroll = ttk.Scrollbar(body, orient='vertical', command=self.tree.yview)
		scroll.pack(side='right', fill='y')
		self.tree.configure(yscrollcommand=scroll.set)
		for key, title in (('words', 'Words (prose)'), ('equations', 'Equations'), ('labels', 'Labels'), ('references', 'References'), ('figures', 'Figures'), ('tables', 'Tables')):
			self.tree.insert('', 'end', iid=key, text=title, values=(f'{self.counts[key]:,}',))
		commands = self.counts['inline_commands']
		self.tree.insert('', 'end', iid='commands', text='Inline commands (configured)', values=(f'{sum(commands.values()):,}',), open=True)
		for name, count in commands.items():
			self.tree.insert('commands', 'end', text='#' + name, values=(f'{count:,}',))
		note = 'Literal source in the current file; includes and generated output are not expanded. Words exclude code, math and raw text. Figure-wrapped tables are counted as tables.'
		if any(view.draft is not None for view in app.active_tab.views):
			note += ' Apply pending component edits to include them.'
		ttk.Label(self.content, text=note, wraplength=540, justify='left').pack(fill='x', pady=(6, 0))
		self.initial_focus = IconButton(self.actions, text='Close', command=self.cancel)
		self.initial_focus.pack(side='right')

	def accept(self) -> None:
		"""Confirm the current statistics dialog selection."""
		self.cancel()
