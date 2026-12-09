"""Multi-file Markdown navigation, anchors, and archive-safe resources."""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
	from pathlib import Path


import pytest
from urllib.parse import urlsplit
from tyx.ui.dialogs.help import HelpBook, LINK, sections
from tyx.core.markdown.index import MarkdownIndex


def test_every_bundled_internal_link_resolves_to_a_page_and_heading() -> None:
	book = HelpBook()
	navigation = book.navigation()
	pages = []
	def walk(node: Any) -> None:
		pages.append(node[0])
		for child in node[3]: walk(child)
	walk(navigation)
	assert len(pages) >= 10
	for page in pages:
		markdown=book.read(page);raw=MarkdownIndex(markdown).raw
		for link in LINK.finditer(markdown):
			if any(span.start<=link.start()<span.end for span in raw):continue
			if urlsplit(link[2]).scheme in ('http','https','mailto'):continue
			path, anchor = book.resolve(page, link[2])
			markdown = book.read(path)
			assert not anchor or anchor in {section.anchor for section in sections(markdown)}, (page, link[2])


def test_relative_links_fragments_and_path_boundaries() -> None:
	book = HelpBook()
	assert book.resolve('editing/equations.md', '../settings.md#keyboard-shortcuts') == ('settings.md', 'keyboard-shortcuts')
	assert book.resolve('editing/spelling.md', '#excluded-source') == ('editing/spelling.md', 'excluded-source')
	for target in ['../../secret.md','/etc/config.md','%2e%2e/%2e%2e/secret.md','javascript:alert(1)','file:///tmp/example.md']:
		with pytest.raises(ValueError): book.resolve('editing/index.md', target)


def test_heading_anchors_ignore_fenced_code_and_disambiguate_duplicates() -> None:
	markdown = '# Guide\n## Another heading\n```typst\n# ignore this\n```\n## Another heading\n'
	assert [section.anchor for section in sections(markdown)] == ['guide', 'another-heading', 'another-heading-1']


def test_linked_page_cycles_do_not_recurse_forever(tmp_path: Path) -> None:
	(tmp_path/'instructions.md').write_text('# Contents\n- [Topic](topic.md)\n')
	(tmp_path/'topic.md').write_text('# Topic\n- [Home](instructions.md)\n## Details\n')
	node = HelpBook(tmp_path).navigation()
	assert node[3][0][1] == 'Topic' and node[3][0][3] == []
