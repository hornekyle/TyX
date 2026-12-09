"""Parse command-line options before importing the graphical application."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path


def main() -> None:
	"""Parse command-line options and dispatch conversion or GUI startup."""
	parser = argparse.ArgumentParser(prog="tyx", description="TyX: a Tkinter writing editor for ordinary Typst documents.")
	parser.add_argument("document", nargs="*", help="Typst/Markdown document or .typz project to edit, PDF/image to view, or LyX document to import")
	parser.add_argument('--import',dest='import_lyx',type=Path,metavar='FILE',help='Convert a LyX document to Typst without the GUI; requires --output')
	parser.add_argument('--output',type=Path,metavar='FILE',help='Destination Typst file for --import')
	parser.add_argument('--inspect-lyx',type=Path,metavar='FILE',help='Read-only structural inspection of a native LyX file; no GUI or conversion')
	parser.add_argument('--json',action='store_true',help='Emit a JSON LyX inspection report')
	parser.add_argument('--tree',action='store_true',help='Include the full source tree in the LyX inspection report')
	parser.add_argument('--repair-window-buttons',action='store_true',help='Inspect a compatible Window Buttons tracker; add --apply to install a backed-up user-local repair')
	parser.add_argument('--apply',action='store_true',help='Apply the requested Window Buttons repair')
	parser.add_argument('--window-buttons-path',type=Path,help='Installed Window Buttons package directory')
	parser.add_argument("--render-threads", type=int, choices=range(1, 65), default=None, metavar="1..64", help="Override saved equation preview threads (default: 4)")
	args = parser.parse_args()
	if args.import_lyx is not None:
		if args.output is None:parser.error('--import requires --output')
		if args.document or args.inspect_lyx or args.json or args.tree or args.repair_window_buttons or args.apply or args.window_buttons_path or args.render_threads is not None:
			parser.error('--import cannot be combined with editor, inspection or repair actions')
		from tyx.services.lyx import write_lyx_import
		try:result=write_lyx_import(args.import_lyx,args.output)
		except (OSError,ValueError) as error:parser.exit(1,str(error)+'\n')
		for finding in result.diagnostics:
			if finding.severity=='warning':print(f'Warning, line {finding.line}: {finding.message}',file=sys.stderr)
		print(f'Imported {args.import_lyx} -> {args.output}')
		return
	if args.output is not None:parser.error('--output requires --import')
	if args.inspect_lyx:
		if args.document or args.repair_window_buttons or args.apply or args.window_buttons_path or args.render_threads is not None:
			parser.error('--inspect-lyx cannot be combined with editor or repair actions')
		from tyx.application.lyx_inspection import inspect_lyx
		try:status=inspect_lyx(args.inspect_lyx,json_output=args.json,include_tree=args.tree)
		except (OSError,ValueError) as error:parser.exit(1,str(error)+'\n')
		if status:parser.exit(status)
		return
	if args.json or args.tree:parser.error('--json and --tree require --inspect-lyx')
	if args.repair_window_buttons:
		from tyx.platform.window_buttons_repair import run_repair
		try:run_repair(apply=args.apply,source_root=args.window_buttons_path)
		except (OSError,ValueError) as error:parser.exit(1,str(error)+'\n')
		return
	if args.apply or args.window_buttons_path:parser.error('--apply and --window-buttons-path require --repair-window-buttons')
	from tyx.application.startup import StartupResources
	from tyx.ui.splash.process import SplashProcess
	with SplashProcess() as splash,StartupResources() as resources:
		splash.progress(8,'Loading editor modules...')
		from tyx.ui.app import Application
		application=Application(args.document,_startup_resources=resources,_startup_splash=splash,render_threads=args.render_threads)
	application.mainloop()

