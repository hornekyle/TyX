"""Validated, portable dock dimensions stored with application preferences."""
from __future__ import annotations
import re

DEFAULT_SIZES={'left':275,'right':275,'top':190,'bottom':190}
DEFAULT_PANEL_ORDER=('references','outline','build_output','find_replace','archive','git','git_history')
PANEL_NAMES=set(DEFAULT_PANEL_ORDER)
GEOMETRY=re.compile(r'(\d+)x(\d+)(?:([+-]\d+)([+-]\d+))?\Z')


def validate_dock_order(values: object) -> list[str]:
	"""Normalize saved panel order, appending panels absent from older settings.

	Parameters
	----------
	values : object
		Ordered list of known panel names.

	Returns
	-------
	list[str]
		Complete panel order, independent of visibility and dock edge.
	"""
	if not isinstance(values,list) or any(not isinstance(name,str) or name not in PANEL_NAMES for name in values):
		raise ValueError('Unknown panel in dock order.')
	if len(values)!=len(set(values)):raise ValueError('Duplicate panel in dock order.')
	return values+[name for name in DEFAULT_PANEL_ORDER if name not in values]


def validate_sizes(values: dict[str, int]) -> dict[str, int]:
	"""Validate dock dimensions and fill omitted edges from the defaults.

	Parameters
	----------
	values : dict[str, int]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, int]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values,dict) or set(values)-DEFAULT_SIZES.keys():raise ValueError('Unknown dock edge size.')
	result=DEFAULT_SIZES.copy()
	for key,value in values.items():
		if isinstance(value,bool) or not isinstance(value,int) or not 80<=value<=16000:raise ValueError('Dock sizes must be whole pixels between 80 and 16000.')
		result[key]=value
	return result


def validate_geometries(values: dict[str, str]) -> dict[str, str]:
	"""Validate saved floating-panel sizes and screen positions.

	Parameters
	----------
	values : dict[str, str]
		Values supplied for validation, lookup or assignment.

	Returns
	-------
	dict[str, str]
		Validated values with supported defaults and normalization applied.
	"""
	if not isinstance(values,dict) or set(values)-PANEL_NAMES:raise ValueError('Unknown floating panel.')
	for value in values.values():
		match=GEOMETRY.fullmatch(value) if isinstance(value,str) else None
		if not match or not all(80<=int(size)<=16000 for size in match.groups()[:2]):raise ValueError('Invalid floating panel size.')
		if any(offset is not None and abs(int(offset))>64000 for offset in match.groups()[2:]):raise ValueError('Invalid floating panel position.')
	return values.copy()


def validate_view_layout(value: object) -> dict[str,object]:
	"""Validate a portable split tree without loading documents or widgets.

	Parameters
	----------
	value : object
		Serialized tree of document placeholders, panel names and splits.

	Returns
	-------
	dict[str, object]
		Independent, normalized tree; an empty object means no saved layout.
	"""
	if value=={}:return {}
	panels:set[str]=set()
	documents=0
	def visit(node: object,depth: int=0) -> dict[str,object]:
		nonlocal documents
		if not isinstance(node,dict) or depth>128:raise ValueError('Invalid workspace split tree.')
		if node=={'document':True} and node['document'] is True:
			documents+=1
			if documents>128:raise ValueError('Too many saved document panes.')
			return {'document':True}
		if set(node)=={'panel'}:
			name=node['panel']
			if not isinstance(name,str) or name not in PANEL_NAMES or name in panels:raise ValueError('Invalid or duplicate workspace panel.')
			panels.add(name)
			return {'panel':name}
		if set(node)!={'orient','ratio','first','second'}:raise ValueError('Invalid workspace split.')
		orient,ratio=node['orient'],node['ratio']
		if orient not in ('horizontal','vertical') or type(ratio) not in (int,float) or not 0<=ratio<=1:
			raise ValueError('Invalid workspace split orientation or proportion.')
		return {'orient':orient,'ratio':float(ratio),'first':visit(node['first'],depth+1),'second':visit(node['second'],depth+1)}
	tree=visit(value)
	if not documents:raise ValueError('A workspace requires at least one document pane.')
	return tree


def reconcile_view_layout(layout: dict[str,object],positions: dict[str,str]) -> dict[str,object]:
	"""Remove non-view panels and insert newly requested ones into the layout."""
	wanted={name for name,position in positions.items() if position=='view'}
	if not wanted:return {}
	present:set[str]=set()
	def prune(node: dict) -> dict[str,object]:
		if 'document' in node:return node
		if 'panel' in node:
			name=node['panel']
			if name not in wanted:return {}
			present.add(name);return node
		first,second=prune(node['first']),prune(node['second'])
		if not first or not second:return first or second
		return {**node,'first':first,'second':second}
	tree=prune(layout) if layout else {'document':True}
	def insert(node: dict,name: str) -> dict[str,object]:
		if 'document' in node:
			return {'orient':'horizontal','ratio':.7,'first':node,'second':{'panel':name}}
		if 'panel' in node:return node
		return {**node,'first':insert(node['first'],name)} if contains_document(node['first']) else {**node,'second':insert(node['second'],name)}
	def contains_document(node: dict) -> bool:
		return 'document' in node or ('first' in node and (contains_document(node['first']) or contains_document(node['second'])))
	for name in sorted(wanted-present):tree=insert(tree,name)
	return tree
