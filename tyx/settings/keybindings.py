"""Action definitions and shortcut validation independent of Tk bindings."""
from __future__ import annotations
from tyx.settings.action_catalog import ACTIONS, DEFAULTS, MODIFIERS


def key_spec(sequence: str) -> tuple[int, str] | None:
	"""Normalize a Tk key sequence for shortcut conflict detection.

	Parameters
	----------
	sequence : str
		Ordered values or key sequence to inspect.

	Returns
	-------
	tuple[int, str] | None
		Collected values in the order and structure defined by this
		operation.
	"""
	sequence=sequence.strip()
	if not sequence:return None
	if not (sequence.startswith('<') and sequence.endswith('>')):raise ValueError('Use Tk key sequences, for example <Control-s>. Separate alternatives with semicolons.')
	parts=sequence[1:-1].split('-');mods=0
	for modifier in parts[:-1]:
		if modifier in ('Key','KeyPress'):continue
		if modifier not in MODIFIERS:raise ValueError(f'Unsupported key modifier: {modifier}')
		mods|=MODIFIERS[modifier]
	key=parts[-1]
	if not key or key in ('KeyPress','KeyRelease') or any(char in key for char in '<> '):raise ValueError('A shortcut must name one key.')
	if key=='ISO_Left_Tab':key='Tab';mods|=1
	if key=='KP_Enter':key='Return'
	return mods,key.lower() if len(key)==1 else key

def validate_shortcuts(values: dict[str, str]) -> dict[str, str]:
	"""Validate action bindings and fill omitted shortcuts from defaults.

	Parameters
	----------
	values : dict[str, str]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, str]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values,dict):raise ValueError('Shortcuts must be a mapping.')
	if set(values)-ACTIONS.keys():raise ValueError('Unknown shortcut action.')
	result={**DEFAULTS,**values};used={}
	for action,value in result.items():
		if not isinstance(value,str):raise ValueError('Shortcut sequences must be text.')
		context=ACTIONS[action][1]
		for sequence in value.split(';'):
			if not sequence.strip():continue
			spec=key_spec(sequence)
			# These contexts deliberately share keys (e.g. Enter in a popup).
			for (other_context,other_spec),other in used.items():
				if other!=action and spec==other_spec and (context==other_context or {'global','editing'}=={context,other_context}):
					raise ValueError(f'{ACTIONS[action][0]} conflicts with {ACTIONS[other][0]}.')
			used[context,spec]=action
	return result

def upgrade_panel_shortcuts(values: dict[str, str]) -> dict[str, str]:
	"""Add panel defaults once, preserving remappings and occupied function keys.

	Parameters
	----------
	values : dict of str to str
		Stored action-to-key-sequence mapping from an earlier preferences
		version.

	Returns
	-------
	dict
		Migrated bindings preserving custom assignments and occupied
		function keys.
	"""
	if not isinstance(values, dict): return values
	result = values.copy()
	for action in ('references_panel', 'outline_panel', 'build_panel'):
		if result.get(action): continue
		spec = key_spec(DEFAULTS[action])
		effective = {**DEFAULTS, **result}
		occupied = any(key_spec(seq) == spec for other, value in effective.items()
			if other != action and other in ACTIONS and ACTIONS[other][1] in ('global','editing') and isinstance(value,str)
			for seq in value.split(';') if seq.strip())
		result[action] = '' if occupied else DEFAULTS[action]
	return result
