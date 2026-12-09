"""Human and JSON reports for read-only native LyX inspection."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import json
from tyx.core.lyx import LyXDocument, Node
from tyx.services.lyx import read_lyx


def inspection_report(document: LyXDocument, *, include_tree: bool=False) -> dict[str,object]:
	"""Describe native structure without interpreting layouts or running TeX.

	Parameters
	----------
	document : LyXDocument
		Parsed document to report.
	include_tree : bool, optional
		Include exact decoded source and a flat, depth-safe tree with parent IDs.

	Returns
	-------
	dict of str to object
		JSON-compatible report. Raw binary input remains available on the API
		document; it is not duplicated in the report.
	"""
	nodes=list(document.root.walk())
	layouts=Counter(node.name for node in nodes if node.kind=='layout')
	insets=Counter(node.name for node in nodes if node.kind=='inset')
	report: dict[str,object]={
		'valid':document.valid,'format':document.metadata.format,'encoding':document.encoding,
		'compressed':document.compressed,'input_bytes':len(document.original_bytes),
		'source_characters':len(document.text),'nodes':len(nodes),
		'header': [{'name':item.name,'value':item.value,'line':item.line} for item in document.metadata.properties],
		'modules':list(document.metadata.modules),'preamble':document.metadata.preamble,
		'local_layout':document.metadata.local_layout,'layouts':dict(sorted(layouts.items())),
		'insets':dict(sorted(insets.items())),
		'tables':[{'line':node.line,'declaration':node.value,'rows':sum(child.kind=='table' and child.name=='row' for child in node.children)} for node in nodes if node.kind=='table' and node.name=='lyxtabular'],
		'unknown_constructs':[{'kind':node.kind,'name':node.name,'line':node.line} for node in nodes if node.unknown],
		'diagnostics':[{'severity':item.severity,'code':item.code,'line':item.line,'message':item.message} for item in document.diagnostics],
	}
	if include_tree:
		flat: list[dict[str,object]]=[]
		pending: list[tuple[Node,int | None,int]]=[(document.root,None,0)]
		while pending:
			node,parent,depth=pending.pop();identity=len(flat)
			flat.append({'id':identity,'parent':parent,'depth':depth,'kind':node.kind,'name':node.name,
				'value':node.value,'start':node.start,'end':node.end,'line':node.line,'end_line':node.end_line,
				'content_start':node.content_start,'content_end':node.content_end,'closed':node.closed,'unknown':node.unknown})
			pending.extend((child,identity,depth+1) for child in reversed(node.children))
		report['source']=document.text;report['tree']=flat
	return report


def inspect_lyx(path: Path, *, json_output: bool=False, include_tree: bool=False) -> int:
	"""Print an inspection report and return its command-line exit status.

	Parameters
	----------
	path : pathlib.Path
		Read-only input document.
	json_output : bool, optional
		Emit structured JSON instead of a human-readable summary.
	include_tree : bool, optional
		Include the complete tree; JSON also includes decoded source.

	Returns
	-------
	int
		Zero for an inspection without errors; one for malformed input.

	Raises
	------
	OSError
		The file cannot be read.
	LyXReadError
		Input cannot be decompressed or exceeds the byte limit.
	"""
	document=read_lyx(path)
	if json_output:print(json.dumps(inspection_report(document,include_tree=include_tree),ensure_ascii=True,indent=2))
	else:
		print(f'LyX structural inspection: {path}')
		print(f'Format: {document.metadata.format}; encoding: {document.encoding}; gzip: {document.compressed}')
		print('Document class: '+', '.join(document.metadata.values('textclass')))
		print('Modules: '+(', '.join(document.metadata.modules) or '(none)'))
		for kind in ('layout','inset'):
			counts=Counter(node.name for node in document.root.walk() if node.kind==kind)
			print(f'{kind.title()}s ({sum(counts.values())}): '+', '.join(f'{name}: {count}' for name,count in sorted(counts.items())))
		print('This is structural inspection; no conversion, rendering or source modification is performed.')
		for item in document.diagnostics:print(f'{item.severity.upper()} [{item.code}] line {item.line}: {item.message}')
		if include_tree:
			pending=[(document.root,0)]
			while pending:
				node,depth=pending.pop()
				if node.children or node.kind in ('layout','inset','table','block'):
					print('  '*min(depth,40)+f'{node.kind} {node.name!r} (lines {node.line}–{node.end_line}, closed={node.closed})')
				pending.extend((child,depth+1) for child in reversed(node.children))
	return 0 if document.valid else 1
