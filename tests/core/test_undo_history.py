"""Undo must stay reversible and bounded during long editing sessions."""
from __future__ import annotations
import random
from tyx.core.document import Document


def test_compound_edits_restore_adjacent_deletions_and_insertions() -> None:
	"""Verify compound edits restore adjacent deletions and insertions."""
	for edits in ([(0,1,''),(1,2,'')],[(1,1,'z'),(1,1,'a')],[(0,1,'X'),(1,2,'Y'),(3,3,'Z')]):
		doc=Document('zabc');doc.replace_many(edits,cursor=2)
		changed=doc.text
		assert doc.undo(4)==2 and doc.text=='zabc'
		assert doc.redo(1)==4 and doc.text==changed


def test_randomized_transactions_round_trip() -> None:
	"""Verify randomized transactions round trip."""
	randomizer=random.Random(208)
	for grouped in (False,True):
		doc=Document('Text λ🙂\nmore');states=[doc.text]
		for _ in range(1000):
			cuts=sorted(randomizer.sample(range(len(doc.text)+1),min(6,len(doc.text)+1)))
			edits=[(a,b,randomizer.choice(['','a','λ🙂','\nmore'])) for a,b in zip(cuts[::2],cuts[1::2])]
			before=doc.text;expected=before
			for a,b,value in sorted(edits,reverse=True):expected=expected[:a]+value+expected[b:]
			doc.replace_many(edits,group='typing' if grouped else None)
			assert doc.text==expected
			if expected!=before and not grouped:states.append(expected)
		if grouped:states=[states[0],doc.text]
		for value in reversed(states[:-1]):
			doc.undo(0);assert doc.text==value
		for value in states[1:]:
			doc.redo(0);assert doc.text==value


def test_typing_and_deletion_coalesce_without_losing_original_text() -> None:
	"""Verify typing and deletion coalesce without losing original text."""
	for initial,edits in [('abc',[(1,1,'x'),(2,2,'y'),(2,3,''),(1,2,'')]),('abcd',[(2,3,''),(1,2,'')]),('abcd',[(1,2,''),(1,2,'')])]:
		doc=Document(initial)
		for edit in edits:doc.replace(*edit,group='typing')
		changed=doc.text
		assert len(doc.undo_stack)==1
		doc.undo(0);assert doc.text==initial
		doc.redo(0);assert doc.text==changed


def test_randomized_single_range_groups_round_trip() -> None:
	"""Verify randomized single range groups round trip."""
	rng=random.Random(2081)
	for _ in range(100):
		doc=Document('abcdef λ🙂');initial=doc.text
		for _ in range(100):
			a,b=sorted((rng.randrange(len(doc.text)+1),rng.randrange(len(doc.text)+1)))
			doc.replace(a,b,rng.choice(('','a','λ','xyz')),group='typing')
		changed=doc.text
		while doc.undo_stack:doc.undo(0)
		assert doc.text==initial
		while doc.redo_stack:doc.redo(0)
		assert doc.text==changed


def test_history_keeps_changed_text_instead_of_document_snapshots() -> None:
	"""Verify history keeps changed text instead of document snapshots."""
	doc=Document('a'*64000)
	for i in range(1200):doc.replace(100,101,'b' if i%2==0 else 'a')
	assert len(doc.undo_stack)==1200
	assert doc.history_bytes<1024*1024
	assert sum(len(c.removed)+len(c.inserted) for step in doc.undo_stack for batch in step.batches for c in batch.changes)==2400
	for _ in range(1200):doc.undo(0)
	assert doc.text=='a'*64000


def test_history_limits_and_redo_branch() -> None:
	"""Verify history limits and redo branch."""
	doc=Document('a');doc.MAX_HISTORY_STEPS=5
	for i in range(20):doc.replace(0,1,str(i))
	assert len(doc.undo_stack)==5
	total=doc.history_bytes;doc.undo(7);assert doc.history_bytes==total
	doc.replace(0,len(doc.text),'branch')
	assert doc.redo_stack==[] and doc._redo_bytes==0
	assert doc.history_bytes==sum(step.nbytes for step in doc.undo_stack)


def test_byte_limit_splits_continuous_group_and_keeps_latest_large_edit() -> None:
	"""Verify byte limit splits continuous group and keeps latest large edit."""
	doc=Document();doc.MAX_HISTORY_BYTES=1500
	for i in range(20):doc.replace(len(doc.text),len(doc.text),'x'*300,group='typing')
	assert doc.history_bytes<=1500
	before=doc.text;doc.replace(0,len(before),'y'*4000)
	assert len(doc.undo_stack)==1
	doc.undo(0);assert doc.text==before
	doc.redo(0);assert doc.text=='y'*4000


def test_cursor_and_rename_metadata_restore_independently() -> None:
	"""Verify cursor and rename metadata restore independently."""
	doc=Document('abc');doc.pending_renames={'a':'b'}
	doc.replace(0,1,'x',cursor=1);doc.pending_renames={'a':'c'}
	assert doc.undo(3)==1 and doc.pending_renames=={'a':'b'}
	assert doc.redo(2)==3 and doc.pending_renames=={'a':'c'}
	assert doc.undo(4)==2
	assert doc.history_bytes==sum(step.nbytes for step in doc.undo_stack+doc.redo_stack)


def test_long_typing_group_and_invalid_compound_edit() -> None:
	"""Verify long typing group and invalid compound edit."""
	import pytest
	doc=Document()
	for i in range(7000):doc.replace(i,i,'λ',group='typing')
	assert len(doc.undo_stack)==1
	doc.undo(0);assert doc.text==''
	doc.redo(0);assert doc.text=='λ'*7000
	previous=(doc.text,doc.revision,len(doc.undo_stack),doc.history_bytes)
	with pytest.raises(ValueError):doc.replace_many([(0,3,''),(2,4,'a')])
	assert (doc.text,doc.revision,len(doc.undo_stack),doc.history_bytes)==previous
