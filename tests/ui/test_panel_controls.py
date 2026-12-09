"""Saved render counts, pool transitions and panel shortcut migrations."""
from __future__ import annotations
from typing import Any, Iterable, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import json
from concurrent.futures import Future
from types import SimpleNamespace
import pytest
from tyx.settings.preferences import Preferences
from tyx.services.rendering import Renderer, Request, Result
from tyx.ui.shortcuts import DEFAULTS, ShortcutManager, validate_shortcuts
from tyx.ui.panels.navigation import NavigationPanel


def test_thread_count_default_save_and_invalid_values(tmp_path: Path) -> None:
	"""Verify thread count default save and invalid values.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json';prefs=Preferences(path)
	assert prefs.render_threads==4
	prefs.save(render_threads=6);prefs.save('icons')
	assert Preferences(path).render_threads==6
	build=path.parent/'build.json';before=build.read_bytes()
	for value in (0,-1,True,2.5,'4',65):
		with pytest.raises(ValueError):prefs.save(render_threads=value)
		assert build.read_bytes()==before
		build.write_text(json.dumps({'render_threads':value}))
		assert Preferences(path).render_threads==4
		build.write_bytes(before)


def test_reconfigure_waits_for_active_batch_and_keeps_results(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Verify reconfigure waits for active batch and keeps results.

	Parameters
	----------
	monkeypatch : pytest.MonkeyPatch
		Fixture for temporary attribute and environment replacements.
	"""
	pools=[]
	class Pool:
		def __init__(self,workers: int) -> None:
			"""Initialize the pool.

			Parameters
			----------
			workers : int
				Test case workers supplied to this regression check.
			"""
			self.workers=workers;self.jobs=[];self.closed=False
		def submit(self,fn: Any,requests: Iterable[Request]) -> Any:
			"""Submit the pool.

			Parameters
			----------
			fn : object
				Callable that supplies the operation result.
			requests : Iterable[Request]
				Test case requests supplied to this regression check.

			Returns
			-------
			object
				Fixture or simulated result consumed by the test.
			"""
			future=Future();future.set_running_or_notify_cancel();self.jobs.append((requests,future));return future
		def shutdown(self,**kwargs: Any) -> None:
			"""Return the shutdown for the pool.

			Parameters
			----------
			**kwargs : dict, optional
				Additional keyword options supplied to the underlying operation.
			"""
			self.closed=True
	def make(renderer: Any) -> Any:
		"""Make the panel controls.

		Parameters
		----------
		renderer : object
			Test case renderer supplied to this regression check.

		Returns
		-------
		object
			Fixture or simulated result consumed by the test.
		"""
		pool=Pool(renderer.workers);pools.append(pool);return pool
	monkeypatch.setattr(Renderer,'make_pool',make)
	r=Renderer();requests=[Request(f'$x_{n}$') for n in range(7)]
	try:
		r.request(requests);r.poll();assert len(pools[0].jobs[0][0])==4
		r.configure(2);r.poll()
		assert len(pools)==1 and not pools[0].closed
		pools[0].jobs[0][1].set_result([Result(q.key,b'png') for q in requests[:4]])
		r.poll()
		assert pools[0].closed and len(pools)==2 and pools[1].workers==2
		assert len(r.cache)==4 and pools[1].jobs[0][0]==tuple(requests[4:6])
		assert list(r.pending)==[requests[6].key]
		r.configure(2);assert not r._restart_pending
	finally:r.close()


def test_old_shortcut_defaults_upgrade_without_losing_customizations(tmp_path: Path) -> None:
	"""Verify old shortcut defaults upgrade without losing customizations.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'preferences.json'
	old={**DEFAULTS,'references_panel':'','outline_panel':'','build_panel':'','save':'<F4>'}
	path.write_text(json.dumps({'shortcuts':old,'shortcut_defaults_version':1}))
	prefs=Preferences(path)
	assert prefs.shortcuts['references_panel']=='<F9>' and prefs.shortcuts['outline_panel']=='<F8>'
	assert prefs.shortcuts['build_panel']=='' and prefs.shortcuts['save']=='<F4>'
	prefs.save(shortcuts={**prefs.shortcuts,'outline_panel':'','references_panel':'<F7>'})
	reloaded=Preferences(path)
	assert reloaded.shortcuts['outline_panel']=='' and reloaded.shortcuts['references_panel']=='<F7>'
	assert reloaded.shortcuts['save']=='<F4>'
	assert validate_shortcuts({})['build_panel']=='<F4>'


def test_collapse_all_closes_nested_nodes() -> None:
	"""Verify collapse all closes nested nodes."""
	closed=[]
	panel=SimpleNamespace(keys={'file':None,'heading':None,'subheading':None,'reference':None},
		tree=SimpleNamespace(item=lambda row,**options:closed.append((row,options['open']))))
	NavigationPanel.collapse_all(panel)
	assert closed==[(key,False) for key in panel.keys]
