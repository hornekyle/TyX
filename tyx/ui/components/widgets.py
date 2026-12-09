"""Compatibility facade for the focused component editor modules.

New implementation imports use equation, blocks, arguments or fragments directly.
The original component class identities remain available at this import path.
"""
from tyx.ui.components.arguments import ArgumentField
from tyx.ui.components.blocks import InlineBlock, InlineFigure, InlineCommand
from tyx.ui.components.equation import InlineEquation
from tyx.ui.components.fragments import FragmentSession
from tyx.ui.editor.editing import ComponentController, EditorController, EditorHost

__all__=['ArgumentField','ComponentController','EditorController','EditorHost','FragmentSession','InlineBlock','InlineCommand','InlineEquation','InlineFigure']
