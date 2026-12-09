"""Markdown decoration is separate from Typst, with shared document semantics."""
from __future__ import annotations
from pathlib import Path
from tyx.core.markdown.document import MarkdownDocument
from tyx.core.markdown.index import MarkdownIndex
from tyx.core.navigation import outline_entries
from tyx.core.prose import prose_words


def test_headings_code_and_typst_like_text_keep_markdown_meaning() -> None:
	"""Verify headings code and Typst like text keep markdown meaning."""
	source='# Heading `code`\n\nSubtitle\n--------\n\n**bold** *italic* _also italic_ ***both***\n\n```typst\n# False heading\n$x$ @ref #figure(caption: [C])[B]\n```\n\n#figure(foo)[bar] $x$ @ref\n'
	index=MarkdownIndex(source)
	assert [entry.title for entry in outline_entries(index)]==['Heading `code`','Subtitle']
	assert [entry.level for entry in outline_entries(index)]==[1,2]
	assert not index.components and not index.commands and not index.references and not index.equations
	styles={(source[span.start:span.end],span.kind) for span in index.formatting}
	assert ('bold','strong') in styles and ('bold','emph') not in styles
	assert ('italic','emph') in styles and ('also italic','emph') in styles
	assert ('both','strong') in styles and ('both','emph') in styles
	assert any(span.kind=='raw_block' and '# False heading' in source[span.start:span.end] for span in index.raw)


def test_links_comments_nested_lists_and_spelling_ranges() -> None:
	"""Verify links comments nested lists and spelling ranges."""
	source='- Parent\n    - Child\n\n[Visible label](https://example.test/path(a))\n<!-- hidden words\n# fake heading -->\n\n~~removed~~ `hidden_code`\n~~~python\nnotprose\n~~~~\n'
	index=MarkdownIndex(source)
	assert len(index.markdown_lists)==2 and len(index.links)==1 and len(index.strikes)==1
	words=[word for _,_,word in prose_words(source,index)]
	assert words==['Parent','Child','Visible','label','removed']
	assert not index.headings


def test_markdown_bytes_round_trip_and_edits_are_undoable(tmp_path: Path) -> None:
	"""Verify markdown bytes round trip and edits are undoable.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	path=tmp_path/'notes.md';original=b'\xef\xbb\xbf# Heading\r\n\r\n**bold** @text\r\n'
	path.write_bytes(original);doc=MarkdownDocument.load(path)
	doc.save();assert path.read_bytes()==original
	doc.replace(doc.text.index('bold'),doc.text.index('bold')+4,'strong')
	assert doc.syntax=='markdown' and doc.dirty and not doc.index.components
	doc.undo(0);assert not doc.dirty
	doc.redo(0);doc.save()
	assert path.read_bytes()==original.replace(b'bold',b'strong')


def test_underscore_emphasis_remains_eligible_for_spelling() -> None:
	"""Verify underscore emphasis remains eligible for spelling."""
	source='_italic words_ and **bold words** with snake_case `hidden`'
	assert [word for _,_,word in prose_words(source,MarkdownIndex(source))]==['italic','words','and','bold','words','with']


def test_list_continuations_are_prose_and_unclosed_links_are_literal() -> None:
	"""Verify list continuations are prose and unclosed links are literal."""
	source='- Parent\n    continuation\n    - Child\n        continued\n\n[a]([b](https://example.test)\n'
	index=MarkdownIndex(source)
	assert len(index.markdown_lists)==2 and not index.raw
	assert 'continuation' in [word for _,_,word in prose_words(source,index)]
	assert len(index.links)==1 and source[index.links[0].start:index.links[0].end]=='[b](https://example.test)'


def test_inline_code_and_comments_are_opaque_to_each_other() -> None:
	"""Verify inline code and comments are opaque to each other."""
	source='`<!-- literal -->` text <!-- ` hidden --> `real code`'
	index=MarkdownIndex(source)
	assert [source[span.start:span.end] for span in index.raw]==['`<!-- literal -->`','`real code`']
	assert [source[span.start:span.end] for span in index.comments]==['<!-- ` hidden -->']


def test_task_checkbox_is_decorated_but_not_spellchecked() -> None:
	"""Verify task checkbox is decorated but not spellchecked."""
	source='- [x] Finished task\n'
	index=MarkdownIndex(source)
	assert any(source[span.start:span.end]=='[x]' for span in index.markers)
	assert [word for _,_,word in prose_words(source,index)]==['Finished','task']


def test_markdown_images_ignore_code_comments_and_resolve_reference_forms() -> None:
	"""Verify markdown images ignore code comments and resolve reference forms."""
	source='![one](folder/a(b).png "Title") ![two](<a b.png>)\n![named][pic] ![pic][] ![pic]\n[pic]: figure.png "Title"\n`![no](x)` <!-- ![no](x) -->\n'
	index=MarkdownIndex(source)
	assert [span.name for span in index.images]==['folder/a(b).png','a b.png','figure.png','figure.png','figure.png']
