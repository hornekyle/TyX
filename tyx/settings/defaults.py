"""Persistent settings defaults independent of GUI construction."""
from tyx.settings.colors import DEFAULT_COLORS

MODES = ("icons", "text", "both")
DOCK_POSITIONS = ("left", "right", "top", "bottom", "floating", "hidden", "view")
DEFAULT_DOCKS = {"references": "left", "outline": "right", "build_output": "hidden", "find_replace": "hidden", "archive": "hidden", "git": "hidden", "git_history": "hidden"}
DEFAULT_EDITOR_BACKGROUND = DEFAULT_COLORS['background']
