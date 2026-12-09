"""Measure native equation rendering with 1, 2, 4 and 6 threads.

Run from the source root::

		python benchmarks/equation_threads.py --output ../benchmark-results

Samples run in fresh processes. A font/native-code warmup precedes timing,
but all measured equations are distinct and no TyX result cache is used.
This times source preparation, compilation and PNG encoding through the
production batch function; it excludes process startup, document parsing,
IPC, Tk polling/painting and font discovery. OS/Typst internal caches are
not forcibly flushed.
"""
from __future__ import annotations
from typing import Any


import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tyx.services.rendering import Request, render_equation, start_render_threads, render_batch
from tyx.core.syntax import Index


def document(count: int, repeat: int) -> str:
	"""Return a reproducible document with distinct, mixed-complexity equations.

	Parameters
	----------
	count : int
		Number of distinct equations in the synthetic benchmark document.
	repeat : int
		Zero-based repetition index used to generate a distinct document.

	Returns
	-------
	str
		Synthetic Typst document with the requested distinct equations.
	"""
	forms = (
		'$ F_(%d) = m a + %d $',
		'$ integral_0^1 x^%d dif x = 1/%d $',
		'$ sum_(k=1)^%d k = %d (%d + 1)/2 $',
		'$ bold(sigma)_(%d) = mat(1, 2; 3, %d) $',
		'$ f_(%d)(x) = frac(sin(x), 1 + x^2) + %d $',
	)
	lines = ['= Synthetic equation rendering benchmark']
	for i in range(count):
		n = 2 + i + count * 10 + repeat * 10000
		form = forms[i % len(forms)]
		lines.extend((f'Equation {i+1}.', form % ((n,) * form.count('%d')), ''))
	return '\n'.join(lines)


def sample(count: int, workers: int, repeat: int) -> dict[str, Any]:
	"""Time native preview rendering using the production worker function.

	Parameters
	----------
	count : int
		Number of distinct equations in the synthetic benchmark document.
	workers : int
		Number of native rendering threads inside the preview process.
	repeat : int
		Zero-based repetition index used to generate a distinct document.

	Returns
	-------
	dict
		Elapsed seconds, workload identifiers and digest of the rendered
		PNG results.
	"""
	source = document(count, repeat)
	index = Index(source)
	requests = [Request(source[span.start:span.end]) for span in index.equations]
	assert len(requests) == len({r.key for r in requests}) == count
	start_render_threads(workers)
	from tyx.services import rendering as render
	try:
		warm = render_batch([Request('$ x + 1 $')])[0]
		if warm.error: raise RuntimeError(warm.error)
		started = time.perf_counter()
		results = render_batch(requests)
		elapsed = time.perf_counter() - started
	finally:
		render._worker_threads.shutdown(wait=True)
	digests = {}
	for result in results:
		if result.error: raise RuntimeError(result.error)
		if not result.png.startswith(b'\x89PNG'): raise RuntimeError('Invalid PNG')
		digests[result.key] = hashlib.sha256(result.png).hexdigest()
	return {'equations':count, 'threads':workers, 'repeat':repeat,
		'seconds':elapsed, 'image_digest':hashlib.sha256(json.dumps(digests,sort_keys=True).encode()).hexdigest()}


def main() -> None:
	"""Run randomized, isolated samples and write all raw measurements."""
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--output', type=Path, default=Path('benchmark-results'))
	parser.add_argument('--counts', type=int, nargs='+', default=[10,50,100,250,500,1000])
	parser.add_argument('--repeats', type=int, default=5)
	parser.add_argument('--sample', type=int, nargs=3, metavar=('COUNT','THREADS','REPEAT'))
	args = parser.parse_args()
	if args.sample:
		print(json.dumps(sample(*args.sample)))
		return
	args.output.mkdir(parents=True, exist_ok=True)
	jobs = [(n,t,r) for n in args.counts for t in (1,2,4,6) for r in range(args.repeats)]
	random.Random(2311).shuffle(jobs)
	rows = []
	with (args.output/'timings.csv').open('w',newline='') as stream:
		writer = csv.DictWriter(stream,fieldnames=['equations','threads','repeat','seconds','image_digest'])
		writer.writeheader()
		for n,t,r in jobs:
			result = subprocess.run([sys.executable,str(Path(__file__).resolve()),'--sample',str(n),str(t),str(r)],
				check=True,capture_output=True,text=True,timeout=180)
			row = json.loads(result.stdout); rows.append(row);writer.writerow(row);stream.flush()
			print(f'{len(rows)}/{len(jobs)}: {n} equations, {t} threads: {row["seconds"]:.3f} s',flush=True)
	import typst
	metadata = {'python':sys.version,'typst':typst.__version__, 'platform':platform.platform(),
		'logical_cpus':os.cpu_count(), 'affinity_cpus':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,
		'counts':args.counts,'repeats':args.repeats,
		'timing':'warm native render_batch; excludes font discovery, process startup, parsing, IPC and Tk polling/painting',
		'cpu_info':Path('/proc/cpuinfo').read_text().split('model name')[1].split('\n')[0].strip(':\t ') if Path('/proc/cpuinfo').exists() else platform.processor()}
	(args.output/'environment.json').write_text(json.dumps(metadata,indent=2)+'\n')
	# Every thread count must produce exactly the same PNGs for a given document.
	for n in args.counts:
		for r in range(args.repeats):
			assert len({row['image_digest'] for row in rows if row['equations']==n and row['repeat']==r})==1
	print('All cross-thread PNG digests match.',flush=True)


if __name__ == '__main__':
	main()
