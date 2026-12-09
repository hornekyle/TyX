"""Bound embedded Typst expressions without consuming surrounding markup."""
from __future__ import annotations
import re
from tyx.core.lexing import IDENT, for_loop_end, group_end, math_end, opaque_end, statement_end, trivia_end


NUMBER = re.compile(r'(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?(?:[a-z]+|%)?')

def expression_end(source: str, start: int) -> int:
	"""Find an embedded expression's end, including postfix/control syntax.

	Parameters
	----------
	source : str
		Literal source containing a hash-introduced expression.
	start : int
		Expression start after the hash, or a bare control keyword in code.

	Returns
	-------
	int
		Exclusive expression boundary. Incomplete groups extend to source end;
		unfinished control headers stop before the next markup line.
	"""
	if start>=len(source):return start
	name=IDENT.match(source,start)
	word=name.group() if name else ''
	keyword_end=name.end() if name else start
	if word=='for':return for_loop_end(source,start) or keyword_end
	if word in ('let','set','show','import','include','return'):
		return statement_end(source,start)
	if word in ('context','not'):
		next_start=trivia_end(source,keyword_end)
		return expression_end(source,next_start) if next_start<len(source) else keyword_end
	if word in ('if','while'):
		i=keyword_end
		has_condition=False
		while i<len(source):
			previous=i;i=trivia_end(source,i)
			if i>=len(source):return i
			if has_condition and source[i] in '[{':
				end=group_end(source,i) or len(source)
				if word=='if':
					other=trivia_end(source,end)
					keyword=IDENT.match(source,other)
					if keyword and keyword.group()=='else':
						body=trivia_end(source,keyword.end())
						if source.startswith('if',body) and (nested:=IDENT.match(source,body)) and nested.group()=='if':return expression_end(source,body)
						if body<len(source) and source[body] in '[{':return group_end(source,body) or len(source)
						return keyword.end()
				return end
			if has_condition and '\n' in source[previous:i] and source[i] not in '(.+-*/':return previous
			if source[i] in ';]}':return i
			end=opaque_end(source,i)
			if end!=i:i=end;has_condition=True
			elif source[i]=='(':
				i=group_end(source,i) or len(source);has_condition=True
			elif token:=IDENT.match(source,i):i=token.end();has_condition=token.group() not in ('and','or','not','in')
			elif source[i].isdigit():
				while i<len(source) and (source[i].isalnum() or source[i] in '.%'):i+=1
				has_condition=True
			elif source[i] in '+-*/%=<>!&|':i+=1;has_condition=False
			elif source[i]=='.':i+=1
			else:return i
		return i
	if name:i=keyword_end
	elif source[start] in '([{':i=group_end(source,start) or len(source)
	elif source[start]=='"':i=opaque_end(source,start)
	elif source[start]=='$':
		i=math_end(source,start) or len(source)
	elif number:=NUMBER.match(source,start):i=number.end()
	elif source[start] in '+-':return expression_end(source,start+1)
	else:return start if source[start] in '])},;' else min(start+1,len(source))
	while i<len(source):
		if source[i] in '([{':i=group_end(source,i) or len(source)
		elif source[i]=='.' and (field:=IDENT.match(source,i+1)):i=field.end()
		else:break
	return i
