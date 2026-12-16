# -*- coding: utf-8 -*-
"""Entry point for the frozen (PyInstaller) build of the Nanomol driver.

PyInstaller needs a script as its entry, so this small module starts the same
window that "nanomol" opens from the command line.
"""

from nanomol.experiments.start_menu import main

main()
