"""Shared word and URL patterns for spelling-region calculations."""
import re

WORD=re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*",re.UNICODE)

URL=re.compile(r'(?:https?://|www\.)\S+|[\w.+-]+@[\w.-]+\.[\w]+')

