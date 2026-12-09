"""Conservative line-based three-way merge planning without GUI dependencies."""
from __future__ import annotations
from dataclasses import dataclass
from difflib import SequenceMatcher

CONFLICT_LINES=('<<<<<<< Editor','||||||| Last saved','=======','>>>>>>> Disk')

def has_conflicts(text: str) -> bool:
	"""Report whether a three-way merge contains unresolved conflicts.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.

	Returns
	-------
	bool
		Whether a three-way merge contains unresolved conflicts.
	"""
	return any(line in (CONFLICT_LINES[0],CONFLICT_LINES[1],CONFLICT_LINES[3]) for line in text.splitlines())

@dataclass(frozen=True)
class MergePart:
	"""One contiguous merge region with exact source alternatives.

	Parameters
	----------
	base : str
		Common ancestor source for this merge region.
	editor : str
		Editor alternative for this merge region.
	disk : str
		On-disk alternative for this merge region.
	result : str
		Proposed or selected merged source for this region.
	conflicts : int, optional
		Number of overlapping edits requiring an explicit merge choice.
		Defaults to ``0``.
	"""
	base: str
	editor: str
	disk: str
	result: str
	conflicts: int = 0

def merge_parts(base: str,editor: str,disk: str) -> list[MergePart]:
	"""Plan independent and overlapping edits, retaining both selectable versions.

	Parameters
	----------
	base : str
		Common ancestor source used for the three-way merge.
	editor : str
		Current unsaved editor source.
	disk : str
		Current source read from disk.

	Returns
	-------
	list of MergePart
		Independent and conflicting source regions with their merge
		alternatives.
	"""
	lines=base.splitlines(keepends=True);edits=[]
	for side,value in enumerate((editor,disk)):
		other=value.splitlines(keepends=True)
		for kind,a,b,c,d in SequenceMatcher(None,lines,other).get_opcodes():
			if kind!='equal':edits.append((a,b,side,other[c:d]))
	edits.sort(key=lambda edit:(edit[0],edit[1],edit[2]));parts=[];cursor=0;i=0
	while i<len(edits):
		first,last=edits[i][:2];group=[edits[i]];i+=1
		while i<len(edits) and (edits[i][0]<last or edits[i][0]==last and first==last and edits[i][0]==edits[i][1]):
			group.append(edits[i]);last=max(last,edits[i][1]);i+=1
		common=''.join(lines[cursor:first])
		if common:parts.append(MergePart(common,common,common,common))
		original=lines[first:last];versions=[]
		for side in (0,1):
			replacement_lines=list(original)
			for a,b,owner,replacement in reversed(group):
				if owner==side:replacement_lines[a-first:b-first]=replacement
			versions.append(replacement_lines)
		mine,theirs=versions;conflicts=0
		if mine==theirs:result=''.join(mine)
		elif mine==original:result=''.join(theirs)
		elif theirs==original:result=''.join(mine)
		else:
			conflicts+=1
			def block(value: list[str]) -> str:
				"""Return the block for the merge parts.

				Parameters
				----------
				value : list[str]
					Value to validate, assign or convert.

				Returns
				-------
				str
					The block for the merge parts.
				"""
				text=''.join(value)
				return text+('\n' if text and not text.endswith('\n') else '')
			result='<<<<<<< Editor\n'+block(mine)+'||||||| Last saved\n'+block(original)+'=======\n'+block(theirs)+'>>>>>>> Disk\n'
		parts.append(MergePart(''.join(original),''.join(mine),''.join(theirs),result,conflicts))
		cursor=last
	common=''.join(lines[cursor:])
	if common:parts.append(MergePart(common,common,common,common))
	# Contiguous differences form one selectable instance. Nonempty common
	# source separates regions, including when a chosen result is a deletion.
	regions: list[MergePart] = []
	for part in parts:
		if regions and (part.editor!=part.disk or not part.result) and (regions[-1].editor!=regions[-1].disk or not regions[-1].result):
			previous=regions.pop()
			part=MergePart(previous.base+part.base,previous.editor+part.editor,previous.disk+part.disk,previous.result+part.result,previous.conflicts+part.conflicts)
		regions.append(part)
	return regions

def merge_text(base: str,editor: str,disk: str) -> tuple[str, int]:
	"""Combine independent edits; retain all three versions at overlapping edits.

	Parameters
	----------
	base : str
		Common ancestor source used for the three-way merge.
	editor : str
		Current unsaved editor source.
	disk : str
		Current source read from disk.

	Returns
	-------
	tuple of (str, int)
		Proposed merged source and number of overlapping edits.
	"""
	if editor==disk:return editor,0
	if editor==base:return disk,0
	if disk==base:return editor,0
	parts=merge_parts(base,editor,disk)
	return ''.join(part.result for part in parts),sum(part.conflicts for part in parts)

