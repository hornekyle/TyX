"""Color variants, HSV editing and unchanged modal return values."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.ui.app import Application

from tests.ui.test_gui import app, pytestmark
from tyx.ui.dialogs.prompts import ColorDialog
from tyx.settings.color_sequence import TAB10, color_variants


def test_palette_has_three_selectable_bordered_variants_per_color(app: Application) -> None:
	"""Verify palette has three selectable bordered variants per color.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=ColorDialog(app,'Color','#112233')
	try:
		assert len(dialog.palette_buttons)==39
		assert all(not button.cget('text') for button in dialog.palette_buttons.values())
		for name,color in (('White','#ffffff'),('Blue',TAB10['blue']),('Parchment','#f5efd9')):
			for version,expected in zip(('Standard','Light','Dark'),color_variants(color)):
				dialog.palette_buttons[name,version].invoke()
				assert dialog.value.get()==expected
		for image in dialog.swatches:
			assert image.get(0,0)==image.get(image.width()-1,image.height()-1)==(0,0,0)
		dialog.palette_buttons['Blue','Light'].invoke();dialog.accept()
		assert dialog.result[1]==color_variants(TAB10['blue'])[1]
	finally:
		if dialog.winfo_exists():dialog.destroy()


def test_hex_input_and_hsv_sliders_stay_in_sync(app: Application) -> None:
	"""Verify hex input and HSV sliders stay in sync.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=ColorDialog(app,'Color','#00ff00')
	try:
		assert [round(channel.get()) for channel in dialog.channels]==[120,100,100]
		assert [int(float(slider.cget('to'))) for slider in dialog.slides]==[360,100,100]
		for channel,value in zip(dialog.channels,(240,100,50)):channel.set(value)
		dialog.sliders()
		assert dialog.value.get()=='#000080'
		dialog.value.set('#ff0000')
		assert [round(channel.get()) for channel in dialog.channels]==[0,100,100]
		dialog.value.set('invalid-color')
		assert dialog.error.cget('text')
		dialog.value.set('#ffffff')
		assert not dialog.error.cget('text')
	finally:dialog.destroy()


def test_hue_and_saturation_survive_slider_changes_through_black(app: Application) -> None:
	"""Verify hue and saturation survive slider changes through black.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=ColorDialog(app,'Color','#00ff00')
	try:
		dialog.channels[2].set(0);dialog.sliders()
		assert dialog.value.get()=='#000000'
		assert [round(channel.get()) for channel in dialog.channels]==[120,100,0]
		dialog.channels[2].set(100);dialog.sliders()
		assert dialog.value.get()=='#00ff00'
		dialog.channels[1].set(0);dialog.sliders()
		assert dialog.value.get()=='#ffffff' and round(dialog.channels[0].get())==120
		dialog.channels[1].set(100);dialog.sliders()
		assert dialog.value.get()=='#00ff00'
	finally:dialog.destroy()


def test_cancel_after_hsv_edit_preserves_cancel_result(app: Application) -> None:
	"""Verify cancel after HSV edit preserves cancel result.

	Parameters
	----------
	app : Application
		Isolated application instance supplied by the test fixture.
	"""
	dialog=ColorDialog(app,'Color','#112233')
	dialog.channels[0].set(180);dialog.sliders();dialog.cancel()
	assert dialog.result==(None,None)
