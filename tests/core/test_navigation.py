from __future__ import annotations
from tyx.core.navigation import outline_entries, reference_targets
from tyx.core.syntax import Index


def test_reference_targets_require_labels_and_structural_elements() -> None:
	source = '= Unlabeled\n= Labeled <intro>\n$x$\n$ y $ <eq>\n#figure(caption: [C])[body] <fig>\nText <note>\n#figure(caption: [T])[#table(columns: 1, [A])] <tab>'
	assert [target.label.name for target in reference_targets(Index(source))] == ['intro', 'eq', 'fig', 'tab']


def test_outline_includes_unlabeled_headings_and_handles_skipped_levels() -> None:
	source = '= First <first>\n=== Deep\n== Sibling\n= Second\n`= Not a heading`\n$x$'
	entries = outline_entries(Index(source))
	assert [entry.title for entry in entries] == ['First', 'Deep', 'Sibling', 'Second']
	assert [entry.level for entry in entries] == [1, 3, 2, 1]
	assert [entry.parent for entry in entries] == [None, 0, 0, None]


def test_heading_recognition_does_not_copy_the_remaining_document() -> None:
	class Source(str):
		def __getitem__(self, key: int | slice) -> str:
			if isinstance(key,slice) and key.stop is None:raise AssertionError('Copied the document suffix')
			return super().__getitem__(key)
	source=Source('Prefix\n= First <first>\n=== Deep\n'+'Plain text. '*1000)
	entries=outline_entries(Index(source))
	assert [entry.title for entry in entries]==['First','Deep']
	assert [entry.parent for entry in entries]==[None,0]
