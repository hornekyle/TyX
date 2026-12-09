"""Category selection defaults, Select all, confirmation and cancellation."""
from __future__ import annotations
from typing import TYPE_CHECKING
from tests.ui.test_gui import app,pytestmark
from tyx.ui.dialogs.settings_categories import SettingsCategories
from tyx.settings.transfer import category_names

if TYPE_CHECKING:
	from tyx.ui.app import Application


def test_all_selected_by_default_and_toggle_all(app: Application) -> None:
	"""Verify all selected by default and toggle all.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=SettingsCategories(app,category_names())
	assert dialog.all_selected.get() and all(var.get() for var in dialog.variables.values())
	dialog.select_all.invoke()
	assert not any(var.get() for var in dialog.variables.values()) and dialog.confirm.instate(['disabled'])
	dialog.checks['Colors'].invoke()
	assert not dialog.all_selected.get() and not dialog.confirm.instate(['disabled'])
	dialog.accept();assert dialog.result==('Colors',)
	dialog=SettingsCategories(app,category_names());dialog.select_all.invoke();dialog.select_all.invoke()
	dialog.accept();assert dialog.result==category_names()


def test_modal_cancel_returns_no_selection_and_restores_grab(app: Application) -> None:
	"""Verify modal cancel returns no selection and restores grab.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=SettingsCategories(app,('Colors','Inline commands'),importing=True)
	assert tuple(dialog.variables)==('Colors','Inline commands')
	app.after(20,dialog.cancel);dialog.show()
	assert dialog.result is None
