"""Launch the tyx package from this directory or its executable ZIP."""
from __future__ import annotations

import runpy


if __name__ == "__main__":
	runpy.run_module("tyx", run_name="__main__", alter_sys=True)
