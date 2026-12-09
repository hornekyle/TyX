"""Validate the two horizontal toolbar bands and their saved locations."""
from __future__ import annotations
import re


def toolbar_layout(value: object) -> dict[str,dict[str,str|int]]:
	"""Validate and normalize the two draggable toolbar locations.

	Parameters
	----------
	value : object
		Value to validate, assign or convert.

	Returns
	-------
	dict[str, dict[str, str | int]]
		Mapping containing the requested or normalized values.
	"""
	if not isinstance(value,dict):raise ValueError('Toolbar locations must be a mapping.')
	result={}
	for name,row in (('main',0),('tabs',1)):
		item=value.get(name,{})
		if not isinstance(item,dict):raise ValueError('Invalid toolbar location.')
		edge=item.get('edge','top');position=item.get('row',row);order=item.get('order',0)
		geometry=item.get('geometry','')
		if edge not in ('top','bottom','floating') or type(position) is not int or position not in (0,1) or type(order) is not int or order not in (0,1):
			raise ValueError('Choose a valid toolbar edge, row and order.')
		if not isinstance(geometry,str) or (geometry and not re.fullmatch(r'[1-9]\d{1,4}x[1-9]\d{0,4}[+-]\d{1,6}[+-]\d{1,6}',geometry)):
			raise ValueError('Invalid floating toolbar geometry.')
		result[name]=dict(edge=edge,row=position,order=order,geometry=geometry)
	return result
