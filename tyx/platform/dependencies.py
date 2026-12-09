"""Read-only interpreter and dependency inventory with advisory versions."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json
import re
import subprocess
import sys


@dataclass(frozen=True)
class PackageStatus:
	name: str
	status: str
	version: str=''
	detail: str=''


@dataclass(frozen=True)
class PythonReport:
	python: Path
	version: str
	detected: str
	packages: tuple[PackageStatus,...]
	warnings: tuple[str,...]=()


PACKAGES=(('Tkinter','tkinter','',None,None),('Pillow','PIL','Pillow','10',None),
	('typst','typst','typst','0.15.2','0.16'),('PyMuPDF','pymupdf','PyMuPDF',None,None),
	('tkinterdnd2','tkinterdnd2','tkinterdnd2','0.7','0.8'),('tomlkit','tomlkit','tomlkit',None,None),
	('backports.zstd','backports.zstd.zipfile','backports.zstd',None,None),('dbus-next (optional)','dbus_next','dbus-next',None,None))


def scan_python(python: Path, *, windows: bool | None=None) -> PythonReport:
	"""Scan the python.

	Parameters
	----------
	python : Path
		Selected Python interpreter executable.
	windows : bool | None, optional
		Whether to enable windows for this operation.

	Returns
	-------
	PythonReport
		Value produced by the requested operation.
	"""
	script='''import importlib,json,sys
try: from importlib import metadata
except ImportError: metadata=None
packages=[]
for label,module,distribution in SPECS:
 if module.startswith('backports.zstd') and sys.version_info[:2]>=(3,14):
  packages.append([label,'Not needed','','Python includes Zstandard ZIP support']);continue
 if module=='dbus_next' and sys.platform!='linux':
  packages.append([label,'Not needed','','Linux desktop integration only']);continue
 try:
  loaded=importlib.import_module(module)
  try: version=metadata.version(distribution) if metadata and distribution else str(getattr(loaded,'TkVersion',''))
  except Exception: version=str(getattr(loaded,'__version__','unknown'))
  packages.append([label,'Detected',version,''])
 except Exception as error: packages.append([label,'Missing/unavailable','',str(error)[:500]])
print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'packages':packages}))
'''.replace('SPECS',repr([(a,b,c) for a,b,c,_,_ in PACKAGES]))
	probe=python;options={}
	if windows if windows is not None else sys.platform=='win32':
		from tyx.platform.windows_installation import console_python
		probe=console_python(python);options['creationflags']=getattr(subprocess,'CREATE_NO_WINDOW',0)
	try:
		result=subprocess.run([str(probe),'-B','-c',script],cwd=str(python.parent),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=25,check=False,shell=False,**options)
		if result.returncode:raise ValueError(result.stderr.strip() or f'Interpreter exited with status {result.returncode}.')
		data=json.loads(result.stdout);version=tuple(data['version']);warnings=[];packages=[]
		if version<(3,10):warnings.append('Python 3.10 or newer is recommended; installation may not run with this interpreter.')
		def numeric(value: str) -> tuple[int,...]:
			"""Return the numeric for the scan python.

			Parameters
			----------
			value : str
				Value to validate, assign or convert.

			Returns
			-------
			tuple[int, ...]
				The numeric for the scan python.
			"""
			return tuple(int(part) for part in re.findall(r'\d+',value)[:3])
		for row,spec in zip(data['packages'],PACKAGES):
			name,status,detected,detail=row;minimum,maximum=spec[3:]
			if status=='Detected' and minimum:
				numbers=numeric(detected)
				if not numbers or numbers<numeric(minimum) or maximum and numbers>=numeric(maximum):
					status='Version warning';detail=f'Recommended: {minimum}'+(f' to below {maximum}' if maximum else ' or newer')+'. Installation is allowed.'
			if status in ('Missing/unavailable','Version warning'):warnings.append(name+': '+(detail or status))
			packages.append(PackageStatus(name,status,detected,detail))
		return PythonReport(python,'.'.join(map(str,version)),data['executable'],tuple(packages),tuple(warnings))
	except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as error:
		message=f'Could not inspect this interpreter: {error}. Installation is still allowed.'
		return PythonReport(python,'Unknown',str(python),tuple(PackageStatus(spec[0],'Unknown','',message) for spec in PACKAGES),(message,))
