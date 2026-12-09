"""Reading-level extraction and formula regressions, independent of Tk."""
from __future__ import annotations
import pytest
from tyx.core.document import Document
from tyx.core.readability import ReadingCounts, prose_text, reading_counts, reading_scores, sentence_count, syllable_count


def test_published_formulas_on_known_counts() -> None:
	# 20 words/sentence, 1.5 syllables/word, 450 letters and 460 letters/digits.
	"""Verify published formulas on known counts."""
	scores=reading_scores(ReadingCounts(100,5,150,450,460))
	assert scores==pytest.approx({'flesch_ease':59.635,'flesch_grade':9.91,'ari':10.236,'coleman_liau':9.18})


def test_literal_prose_excludes_code_equations_comments_and_raw() -> None:
	"""Verify literal prose excludes code equations comments and raw."""
	source='A clear sentence.\n#let hidden = "Secret code words."\n// More hidden prose.\n'
	source+='/* Hidden block words. */\n$x^2$ <eq> @eq `Hidden raw text.`\n'
	source+='#figure(caption:[A short caption.])[Some body words.]\n#note(title:"Hidden title")[Another body.]'
	document=Document(source,inline_commands=['note'])
	text=prose_text(document)
	assert reading_counts(text).words==11
	assert reading_counts(text).sentences==4
	for word in ('hidden','Secret','Hidden','code','title','eq'):assert word not in text
	assert not document.dirty and document.text==source


def test_paragraph_heading_list_and_caption_boundaries() -> None:
	"""Verify paragraph heading list and caption boundaries."""
	doc=Document('= Heading\n\nOne sentence\nwrapped across two lines\n\n'
		'- First item\n- Second item\n\n#figure(caption:[Caption])[Body]')
	assert reading_counts(prose_text(doc)).sentences==6


@pytest.mark.parametrize('text,count',[
	('Dr. Smith writes well. He teaches.',2),
	('U.S. students measure 3.14 units. Really?! Yes.',3),
	('One sentence\nwrapped across lines',1),
	('One fragment\n\nAnother fragment',2),
	('\n  \n !!! ',0),
	('A quoted sentence!" Then another.',2),
])
def test_sentence_segmentation(text: str,count: int) -> None:
	"""Verify sentence segmentation.

	Parameters
	----------
	text : str
		Text to inspect, display or transform.
	count : int
		Number of values to process or retain.
	"""
	assert sentence_count(text)==count


@pytest.mark.parametrize('word,count',[
	('cat',1),('reading',2),('engineering',4),('mechanical',4),('industrial',4),
	('university',5),('table',2),('walked',1),('needed',2),('boxes',2),
	('makes',1),('science',2),('quiet',2),('well-known',2),("reader’s",2),('2026',1),
])
def test_syllable_estimates(word: str,count: int) -> None:
	"""Verify syllable estimates.

	Parameters
	----------
	word : str
		Word to inspect, check or add to the dictionary.
	count : int
		Number of values to process or retain.
	"""
	assert syllable_count(word)==count


def test_no_prose_is_na_and_formula_values_are_not_clipped() -> None:
	"""Verify no prose is na and formula values are not clipped."""
	counts=reading_counts(prose_text(Document('// comment\n$ x $\n#let x = 1')))
	assert counts.words==counts.sentences==0
	assert all(value is None for value in reading_scores(counts).values())
	assert reading_scores(reading_counts('The cat sat.'))['flesch_ease']>100


def test_punctuation_is_not_counted_as_letters_or_digits() -> None:
	"""Verify punctuation is not counted as letters or digits."""
	counts=reading_counts("A well-known reader's 42 words.")
	assert counts.words==5 and counts.sentences==1
	assert counts.letters==22 and counts.characters==24
