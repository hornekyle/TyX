"""Offline English reading-level estimates from literal Typst prose."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	from tyx.core.document import Document


from collections import Counter
from dataclasses import dataclass
import re
import unicodedata
from tyx.core.statistics import WORD


METRICS = (
	('flesch_ease', 'Flesch Reading Ease',
	'206.835 - 1.015 × (W/S) - 84.6 × (Y/W)',
	'Uses words per sentence and syllables per word. Higher is easier; the usual scale is 0–100.'),
	('flesch_grade', 'Flesch–Kincaid Grade Level',
	'0.39 × (W/S) + 11.8 × (Y/W) - 15.59',
	'Uses the same averages to estimate a U.S. school grade. Lower is easier.'),
	('ari', 'Automated Readability Index',
	'4.71 × (C/W) + 0.5 × (W/S) - 21.43',
	'Uses letters/digits per word and words per sentence to estimate a U.S. school grade.'),
	('coleman_liau', 'Coleman–Liau Index',
	'0.0588 × (100 × L/W) - 0.296 × (100 × S/W) - 15.8',
	'Uses letters and sentences per 100 words to estimate a U.S. school grade.'),
)
ABBREVIATIONS = frozenset(('mr','mrs','ms','dr','prof','sr','jr','st','vs','etc','fig','figs',
	'eq','eqs','no','nos','vol','dept','approx','inc','e.g','i.e','et al'))
SYLLABLE_EXCEPTIONS = {
	'are':1,'area':3,'being':2,'business':2,'cafe':2,'create':2,'created':3,'creates':2,
	'creating':3,'every':2,'family':3,'fire':1,'hour':1,'hours':1,'industrial':4,
	'interest':3,'naive':2,'people':2,'poem':2,'poems':2,'poetry':3,'quiet':2,
	'queue':1,'queued':1,'queues':1,'queuing':2,'real':1,'really':2,'science':2,
	'scientific':4,'serious':3,'syllable':3,'these':1,'those':1,'usually':4,
}


@dataclass(frozen=True)
class ReadingCounts:
	words: int
	sentences: int
	syllables: int
	letters: int
	characters: int


def prose_text(document: Document) -> str:
	"""Extract indexed prose, preserving block boundaries and hiding Typst syntax.

	Headings, captions, bodies and list items are separate prose blocks. Code,
	math, comments, raw examples, labels and references contribute no words.
	Includes and generated output are not expanded.

	Parameters
	----------
	document : Document
		Document supplying canonical source and its syntax index.

	Returns
	-------
	str
		Indexed literal prose separated at paragraph and structural
		boundaries.
	"""
	source, index = document.text, document.index
	text = [' '] * len(source)
	for span in index.prose_ranges: text[span.start:span.end] = source[span.start:span.end]
	cuts = {0, len(source)}
	for span in index.headings: cuts.update((span.start, span.end))
	for item in index.list_items: cuts.update((item.line_start, item.line_end))
	for figure in index.figures:
		for span in (figure.caption, figure.body): cuts.update((span.start, span.end))
	for command in index.custom_commands: cuts.update((command.body.start, command.body.end))
	ordered_cuts = sorted(cuts)
	return '\n\n'.join(''.join(text[a:b]) for a,b in zip(ordered_cuts, ordered_cuts[1:]))


def syllable_count(word: str) -> int:
	"""Estimate English syllables with vowel groups and common spelling rules.

	This is a spelling heuristic, not a pronunciation dictionary. Hyphenated
	parts are counted separately; numeric tokens count as one syllable.

	Parameters
	----------
	word : str
		Word token whose English syllables are estimated.

	Returns
	-------
	int
		Estimated English syllables, with a minimum of one per token.
	"""
	word = ''.join(c for c in unicodedata.normalize('NFKD', word.casefold()) if not unicodedata.combining(c))
	if '-' in word: return sum(syllable_count(part) for part in word.split('-') if part)
	word = word.replace('’', "'")
	if word.endswith("'s"): word = word[:-2]
	word = re.sub('[^a-z]', '', word)
	if not word: return 1
	if word in SYLLABLE_EXCEPTIONS: return SYLLABLE_EXCEPTIONS[word]
	count = len(re.findall('[aeiouy]+', word))
	if word.endswith('e') and not re.search(r'[^aeiouy]le$|[aeiouy]e$', word): count -= 1
	if word.endswith('ed') and len(word)>3 and word[-3] not in 'tdaeiouy': count -= 1
	if word.endswith('es') and len(word)>3 and word[-3] not in 'aeiouy' and not re.search(r'(?:[sxz]|[cs]h)es$', word): count -= 1
	return max(1, count)


def sentence_count(text: str) -> int:
	"""Count punctuation-delimited sentences and unterminated prose blocks.

	Paragraphs/structural blocks end a fragment even without punctuation.
	Common abbreviations, initials and decimal points do not end sentences.

	Parameters
	----------
	text : str
		Text to inspect or transform, without changing the caller's buffer.

	Returns
	-------
	int
		Count of terminated sentences and remaining prose fragments.
	"""
	count = 0
	for paragraph in re.split(r'\n[ \t]*\n+', text):
		start = 0
		for match in re.finditer(r'[.!?]+', paragraph):
			at, end = match.span()
			if match.group()=='.':
				if at and end<len(paragraph) and paragraph[at-1].isdigit() and paragraph[end].isdigit(): continue
				previous = re.search(r'([A-Za-z]+(?:\.[A-Za-z]+)*)$', paragraph[:at])
				if previous:
					word = previous[1]
					if word.casefold() in ABBREVIATIONS or len(word)==1 and word.isupper() or re.fullmatch(r'(?:[A-Za-z]\.)+[A-Za-z]', word): continue
			if WORD.search(paragraph, start, end): count += 1
			start = end
		if WORD.search(paragraph, start): count += 1
	return count


def reading_counts(text: str) -> ReadingCounts:
	"""Count the inputs to all four formulas from the same extracted prose.

	Parameters
	----------
	text : str
		Extracted prose, including punctuation and structural block
		separators.

	Returns
	-------
	ReadingCounts
		Inputs shared by the four reading-level formulas.
	"""
	words = [match.group() for match in WORD.finditer(text)]
	frequencies = Counter(words)
	return ReadingCounts(len(words), sentence_count(text),
		sum(syllable_count(word)*count for word,count in frequencies.items()),
		sum(char.isalpha() for word in words for char in word),
		sum(char.isalnum() for word in words for char in word))


def reading_scores(counts: ReadingCounts) -> dict[str, float | None]:
	"""Evaluate published formulas, retaining raw values rather than clipping.

	Parameters
	----------
	counts : ReadingCounts
		Word, sentence, syllable, letter and character totals.

	Returns
	-------
	dict of str to float or None
		Unclipped scores; values are unavailable when there are no words or
		sentences.
	"""
	w,s,y,l,c = counts.words,counts.sentences,counts.syllables,counts.letters,counts.characters
	if not w or not s: return {key:None for key,*_ in METRICS}
	return {'flesch_ease':206.835-1.015*w/s-84.6*y/w,
		'flesch_grade':0.39*w/s+11.8*y/w-15.59,
		'ari':4.71*c/w+0.5*w/s-21.43,
		'coleman_liau':0.0588*(100*l/w)-0.296*(100*s/w)-15.8}


def ease_description(score: float) -> str:
	"""Interpret the usual Reading Ease bands without limiting extreme scores.

	Parameters
	----------
	score : float
		Unclipped Flesch Reading Ease score.

	Returns
	-------
	str
		Human-readable label for the usual Flesch Reading Ease band.
	"""
	for threshold,label in ((90,'Very easy'),(80,'Easy'),(70,'Fairly easy'),(60,'Standard'),
		(50,'Fairly difficult'),(30,'Difficult')):
		if score >= threshold: return label
	return 'Very difficult'
