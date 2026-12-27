"""On-demand local Web Workbench package for MemDock."""

from __future__ import annotations

from memdock.workbench.launcher import create_desktop_shortcut, launch_workbench
from memdock.workbench.server import WorkbenchServer

__all__ = ["WorkbenchServer", "create_desktop_shortcut", "launch_workbench"]
