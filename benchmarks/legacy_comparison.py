"""Compare serial 0.21.1 rendering with shared fonts and four threads.

Compare the original 0.21.1 render function with shared fonts and four
threads.

Pass the original archive and an output JSON path. Each timed sample
renders 100 distinct equations in a fresh subprocess after a one-equation
warmup.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmarks.equation_threads import document


def main() -> None:
	"""Collect exact original-renderer timings without adding an emulation path."""
	parser=argparse.ArgumentParser(description=__doc__)
	parser.add_argument('archive',type=Path)
	parser.add_argument('output',type=Path)
	args=parser.parse_args()
	code='''import sys,json,time,hashlib
sys.path.insert(0,sys.argv[1])
from tyx.render import Request,render_equation
source=json.load(sys.stdin)
assert render_equation(Request('$x+1$')).png
requests=[Request(s) for s in source]
t=time.perf_counter()
results=[render_equation(r) for r in requests]
elapsed=time.perf_counter()-t
assert all(r.png and not r.error for r in results)
digests={r.key:hashlib.sha256(r.png).hexdigest() for r in results}
print(json.dumps({'seconds':elapsed,'image_digest':hashlib.sha256(json.dumps(digests,sort_keys=True).encode()).hexdigest()}))
'''
	from tyx.core.syntax import Index
	rows=[]
	for repeat in range(3):
		source=document(100,repeat)
		equations=[source[s.start:s.end] for s in Index(source).equations]
		result=subprocess.run([sys.executable,'-c',code,str(args.archive.resolve())],
			input=json.dumps(equations),text=True,capture_output=True,check=True,timeout=90)
		row=json.loads(result.stdout);row['repeat']=repeat;rows.append(row)
		print(row,flush=True)
	args.output.write_text(json.dumps({'version':'0.21.1','equations':100,'runs':rows,
		'median_seconds':statistics.median(r['seconds'] for r in rows)},indent=2)+'\n')


if __name__=='__main__':main()
