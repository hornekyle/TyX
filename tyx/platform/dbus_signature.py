"""Keep Python annotations separate from dbus-next wire signatures."""
from __future__ import annotations
from typing import Any, TypeVar, cast


from collections.abc import Callable

Function = TypeVar('Function', bound=Callable[..., Any])


def wire_signature(decorator: Callable[[Callable[..., Any]], Any], *,
	output: str = '', **inputs: str) -> Callable[[Function], Function]:
	"""Apply a D-Bus decorator without replacing Python type hints.

	Parameters
	----------
	decorator : callable
		Decorator supplied by dbus-next for a method, signal or property.
	output : str, optional
		D-Bus signature for the returned wire values.
	**inputs : str
		D-Bus input signatures keyed by Python parameter name.

	Returns
	-------
	callable
		Decorator preserving the function's Python signature. The native
		decorator retains its separately captured wire metadata.
	"""
	def decorate(function: Function) -> Function:
		"""Decorate the wire signature.

		Parameters
		----------
		function : Function
			Callable that supplies the operation result.

		Returns
		-------
		Function
			Value produced by the requested operation.
		"""
		annotations = function.__annotations__
		function.__annotations__ = dict(inputs, **({'return': output} if output else {}))
		try:
			return cast(Function, decorator(function))
		finally:
			function.__annotations__ = annotations
	return decorate
