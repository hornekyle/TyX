"""Return aliases retain configurable shortcut conflict checking."""
from __future__ import annotations
from types import SimpleNamespace
import pytest
from tyx.ui.shortcuts import key_spec, event_spec, validate_shortcuts


def test_keypad_alias_normalization_and_old_completion_settings() -> None:
	"""Verify keypad alias normalization and old completion settings."""
	assert key_spec('<Control-KP_Enter>')==key_spec('<Control-Return>')
	assert event_spec(SimpleNamespace(keysym='KP_Enter',state=4|16))==key_spec('<Control-Return>')
	validate_shortcuts({'completion_accept':'<Tab>;<Return>;<KP_Enter>'})
	with pytest.raises(ValueError,match='conflicts'):
		validate_shortcuts({'find_all':'<KP_Enter>','find_close':'<Return>'})
