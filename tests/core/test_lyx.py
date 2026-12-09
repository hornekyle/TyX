"""Exercise native structure, exact retention and malformed-input recovery."""
from __future__ import annotations
import gzip
import json
from pathlib import Path
import random
import pytest
from tyx.core.lyx import LyXDocument, LyXReadError, parse_lyx
from tyx.application.lyx_inspection import inspection_report
from tyx.services.lyx import read_lyx


def native(body: str='', header: str='', counter: int=620) -> bytes:
	"""Return the native for the LyX.

	Parameters
	----------
	body : str, optional
		Body content or syntax node being processed.
	header : str, optional
		Test case header supplied to this regression check.
	counter : int, optional
		Test case counter supplied to this regression check.

	Returns
	-------
	bytes
		The native for the LyX.
	"""
	return (f'#LyX fixture\n\\lyxformat {counter}\n\\begin_document\n\\begin_header\n'
		'\\textclass article\n'+header+'\\end_header\n\\begin_body\n'+body+
		'\\end_body\n\\end_document\n').encode('utf-8')


def assert_spans(document: LyXDocument) -> None:
	"""Return the assert spans for the LyX.

	Parameters
	----------
	document : LyXDocument
		Source document or shared document model.
	"""
	for node in document.root.walk():
		assert 0<=node.start<=node.content_start<=node.content_end<=node.end<=len(document.text)
		if node.children:
			cursor=node.content_start
			for child in node.children:
				assert child.start==cursor
				cursor=child.end
			assert cursor==node.content_end
		assert document.raw(node)==document.text[node.start:node.end]


@pytest.mark.parametrize('counter',[544,620,643])
def test_native_envelope_and_exact_paragraph_source(counter: int) -> None:
	"""Verify native envelope and exact paragraph source.

	Parameters
	----------
	counter : int
		Test case counter supplied to this regression check.
	"""
	source=native('\\begin_layout Custom Name\nα\u2028β\nphysical continuation  \n\\end_layout\n',counter=counter)
	document=parse_lyx(source)
	assert document.valid and document.diagnostics==()
	assert document.original_bytes==source and document.metadata.format==counter
	paragraph=next(node for node in document.root.walk() if node.kind=='layout')
	assert paragraph.name=='Custom Name' and not paragraph.unknown
	assert len(paragraph.children)==2
	assert 'α\u2028β\nphysical continuation  \n' in document.raw(paragraph)
	assert_spans(document)


def test_header_and_formula_payloads_cannot_close_outer_structure() -> None:
	"""Verify header and formula payloads cannot close outer structure."""
	header=('\\language english\n\\language german\n\\future_property literal\\value\n'
		'\\begin_modules\nmodule-one\nmodule-two\n\\end_modules\n'
		'\\begin_preamble\n\\end_document\n\\begin_layout fake\n\\end_preamble\n'
		'\\begin_local_layout\nFormat 100\n\\end_body\n\\end_local_layout\n'
		'\\branch alternate\n\\selected 1\n\\end_branch\n'
		'\\index Index\n\\shortcut idx\n\\end_index\n')
	body=('\\begin_layout Standard\n\\begin_inset Formula \\[\n'
		'\\begin_layout fake\n\\end_body\nx^2\n\\]\n\\end_inset\n\\end_layout\n')
	document=parse_lyx(native(body,header))
	assert document.valid
	assert document.metadata.values('language')==('english','german')
	assert document.metadata.values('future_property')==('literal\\value',)
	assert document.metadata.modules==('module-one','module-two')
	assert document.metadata.preamble=='\\end_document\n\\begin_layout fake\n'
	assert document.metadata.local_layout=='Format 100\n\\end_body\n'
	assert [n.name for n in document.root.walk() if n.kind=='layout']==['Standard']
	assert_spans(document)


def test_lists_unknown_blocks_and_nested_insets_are_preserved() -> None:
	"""Verify lists unknown blocks and nested insets are preserved."""
	body=('\\begin_layout Itemize\nfirst\n\\end_layout\n\\begin_deeper\n'
		'\\begin_layout Enumerate\n\\begin_inset FutureWidget literal\n'
		'\\begin_futureblock arg\nraw data\n\\end_futureblock\n'
		'\\begin_layout Custom Cell\n\\future_directive value\n\\end_layout\n'
		'\\end_inset\n\\end_layout\n\\end_deeper\n')
	document=parse_lyx(native(body,counter=9999))
	assert document.valid
	assert {n.name for n in document.root.walk() if n.unknown}>={'FutureWidget','futureblock','future_directive'}
	assert {d.code for d in document.diagnostics}>={'unknown-construct','unknown-directive','unverified-format'}
	assert_spans(document)


def test_hybrid_table_cells_and_literal_angle_brackets() -> None:
	"""Verify hybrid table cells and literal angle brackets."""
	body=('\\begin_layout Standard\n\\begin_inset Tabular\n'
		'<lyxtabular version="3" rows="1" columns="1">\n<features>\n<column>\n<row>\n<cell>\n'
		'\\begin_inset Text\n\\begin_layout Plain Layout\n<row>\n</cell>\n'
		'\\end_layout\n\\end_inset\n</cell>\n</row>\n<future-tag literal="yes">\n'
		'</lyxtabular>\n\\end_inset\n\\end_layout\n')
	document=parse_lyx(native(body))
	assert document.valid
	assert len([n for n in document.root.walk() if n.kind=='table' and n.name=='row'])==1
	assert any(d.code=='unknown-table-tag' for d in document.diagnostics)
	assert inspection_report(document)['tables']==[{'line':10,'declaration':'version="3" rows="1" columns="1"','rows':1}]
	assert_spans(document)


def test_bom_crlf_gzip_and_legacy_bytes_are_retained() -> None:
	"""Verify bom CRLF gzip and legacy bytes are retained."""
	source=b'\xef\xbb\xbf'+native('\\begin_layout Standard\ncaf\u00e9\n\\end_layout\n').replace(b'\n',b'\r\n')
	compressed=gzip.compress(source)
	plain=parse_lyx(source);packed=parse_lyx(compressed)
	assert plain.valid and packed.valid and packed.compressed
	assert packed.original_bytes==compressed and plain.original_bytes==source
	assert packed.text==plain.text and '\r\n' in plain.text
	assert_spans(plain)
	legacy=parse_lyx(source.replace('é'.encode(),b'\xe9'))
	assert not legacy.valid and legacy.encoding=='utf-8-surrogateescape'
	assert legacy.text.encode('utf-8',errors='surrogateescape')==legacy.original_bytes
	json.dumps(inspection_report(legacy,include_tree=True),ensure_ascii=True)


@pytest.mark.parametrize('source,code',[
	(b'', 'missing-format'),
	(native().replace(b'620',b'non-numeric'),'invalid-format'),
	(native().replace(b'620',b'9'*5000),'invalid-format'),
	(native().replace(b'\\begin_document',b'\\lyxformat 620\n\\begin_document'),'duplicate-format'),
	(native().replace(b'\\end_header',b'\\end_header stray'),'closing-arguments'),
	(native('\\end_layout\n'),'unexpected-close'),
	(native('\\begin_layout\n'),'missing-name'),
	(native('\\begin_inset Text\n\\end_inset\n'),'invalid-context'),
	(native('\\begin_layout Standard\nunfinished\n'),'missing-close'),
	(native()+b'\\begin_future\n\\end_future\n','outside-document'),
	(native()+b'prose outside\n','outside-document'),
	(native().replace(b'\\begin_header',b'\\begin_header\n\\begin_header'),'invalid-context'),
	(native().replace(b'\\end_header',b'\\end_header\n\\begin_header\n\\end_header'),'header-envelope'),
])
def test_malformed_sources_are_diagnosed_without_losing_source(source: bytes, code: str) -> None:
	"""Verify malformed sources are diagnosed without losing source.

	Parameters
	----------
	source : bytes
		LyX or LaTeX source being parsed or translated.
	code : str
		Source code to inspect, translate or render.
	"""
	document=parse_lyx(source)
	assert not document.valid and code in {d.code for d in document.diagnostics}
	assert document.original_bytes==source
	assert_spans(document)


def test_missing_closer_recovery_and_document_order() -> None:
	"""Verify missing closer recovery and document order."""
	document=parse_lyx(native('\\begin_layout Standard\nfirst\n\\begin_layout Standard\nsecond\n\\end_layout\n'))
	paragraphs=[n for n in document.root.walk() if n.kind=='layout']
	assert len(paragraphs)==2 and not paragraphs[0].closed and paragraphs[1].closed
	assert_spans(document)
	wrong_order=b'\\lyxformat 620\n\\begin_document\n\\begin_body\n\\end_body\n\\begin_header\n\\end_header\n\\end_document'
	assert 'header-order' in {d.code for d in parse_lyx(wrong_order).diagnostics}
	assert 'format-order' in {d.code for d in parse_lyx(native().replace(b'\\lyxformat 620\n',b'').replace(b'\\begin_document\n',b'\\begin_document\n\\lyxformat 620\n')).diagnostics}


def test_bounded_plain_and_gzip_loading(tmp_path: Path) -> None:
	"""Verify bounded plain and gzip loading.

	Parameters
	----------
	tmp_path : Path
		Isolated temporary directory supplied by pytest.
	"""
	with pytest.raises(ValueError):parse_lyx(b'',max_bytes=0)
	with pytest.raises(LyXReadError):parse_lyx(b'12345',max_bytes=4)
	with pytest.raises(LyXReadError):parse_lyx(gzip.compress(b'a'*10000),max_bytes=1000)
	for broken in (b'\x1f\x8b',gzip.compress(native())[:-5]):
		with pytest.raises(LyXReadError):parse_lyx(broken)
	path=tmp_path/'source.lyx';path.write_bytes(native())
	before=path.stat()
	assert read_lyx(path).valid and path.read_bytes()==native()
	assert path.stat().st_mtime_ns==before.st_mtime_ns
	with pytest.raises(LyXReadError):read_lyx(path,max_bytes=4)


def test_deep_tree_is_safe_to_parse_walk_and_report() -> None:
	"""Verify deep tree is safe to parse walk and report."""
	source=native('\\begin_deeper\n'*1200+'\\begin_layout Standard\ntext\n\\end_layout\n'+'\\end_deeper\n'*1200)
	document=parse_lyx(source)
	assert document.valid
	report=inspection_report(document,include_tree=True)
	encoded=json.dumps(report)
	assert '"depth": 1204' in encoded
	assert_spans(document)


def test_seeded_malformed_marker_streams_keep_consistent_ranges() -> None:
	"""Verify seeded malformed marker streams keep consistent ranges."""
	rng=random.Random(52)
	markers=['\\begin_layout Standard','\\end_layout','\\begin_inset Text','\\end_inset','\\begin_deeper','\\end_deeper','literal','\\end_body']
	for _ in range(100):
		source=native('\n'.join(rng.choices(markers,k=30))+'\n')
		document=parse_lyx(source)
		assert_spans(document)
