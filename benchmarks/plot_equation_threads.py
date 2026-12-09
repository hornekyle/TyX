"""Plot measured equation rendering times; requires Matplotlib and NumPy."""
from __future__ import annotations
import argparse
import csv
from pathlib import Path
import statistics
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main() -> None:
	"""Save median/IQR series and a numerical summary from raw timing samples."""
	parser=argparse.ArgumentParser(description=__doc__)
	parser.add_argument('directory',type=Path)
	args=parser.parse_args()
	with (args.directory/'timings.csv').open() as stream:rows=list(csv.DictReader(stream))
	counts=sorted({int(r['equations']) for r in rows})
	summary=[]
	fig,ax=plt.subplots(figsize=(8.4,5.3),layout='constrained')
	colors={1:'#777777',2:'#1f77b4',4:'#2ca02c',6:'#9467bd'}
	for threads in (1,2,4,6):
		values=[np.array([float(r['seconds']) for r in rows if int(r['equations'])==n and int(r['threads'])==threads]) for n in counts]
		medians=np.array([np.median(v) for v in values])
		low=np.array([np.quantile(v,.25) for v in values]);high=np.array([np.quantile(v,.75) for v in values])
		ax.plot(counts,medians,marker='o',markersize=4,color=colors[threads],
			linestyle='--' if threads==1 else '-',label='1 thread (baseline)' if threads==1 else f'{threads} threads')
		ax.fill_between(counts,low,high,color=colors[threads],alpha=.10,linewidth=0)
		for n,v in zip(counts,values):
			summary.append({'equations':n,'threads':threads,'runs':len(v),'median_seconds':float(np.median(v)),
				'mean_seconds':float(np.mean(v)),'std_seconds':float(np.std(v,ddof=1)),
				'q25_seconds':float(np.quantile(v,.25)),'q75_seconds':float(np.quantile(v,.75))})
	ax.set(xlabel='Number of equations in document',ylabel='Rendering time (s)',
		title='TyX equation rendering · 1, 2, 4 and 6 threads',xlim=(0,max(counts)*1.03),ylim=(0,None))
	ax.spines[['top','right']].set_visible(False)
	ax.legend(frameon=False,loc='upper left')
	fig.supxlabel('Median of 5 runs; shading: interquartile range. Shared fonts warmed; no TyX image cache.\nNative rendering only: excludes process startup, document parsing and GUI work.',fontsize=9)
	fig.savefig(args.directory/'equation-rendering-threads.png',dpi=200)
	fig.savefig(args.directory/'equation-rendering-threads.svg')
	with (args.directory/'summary.csv').open('w',newline='') as stream:
		writer=csv.DictWriter(stream,fieldnames=summary[0]);writer.writeheader();writer.writerows(summary)
	for n in counts:
		data={r['threads']:r['median_seconds'] for r in summary if r['equations']==n}
		print(n, ' '.join(f'{t}t={data[t]:.4f}s ({data[1]/data[t]:.2f}x)' for t in (1,2,4,6)))


if __name__=='__main__':main()
