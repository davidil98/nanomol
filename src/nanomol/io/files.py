# -*- coding: utf-8 -*-
"""File dialogs for the Qt application.

The data file object no longer chooses its own path: that decision belongs to
the UI. This module keeps the dialog and the object together, so the rest of
the code can ask for "a new data file" without importing Qt dialogs everywhere.
"""

import os
from datetime import date

from PyQt6 import QtCore, QtWidgets

from nanomol.utils.hdf5_datafile import hdf5_datafile

FILE_FILTER = 'HDF5 files (*.hdf5 *.h5);;All files (*)'
DEFAULT_SUFFIX = '.hdf5'

# last folder is remembered per user, not per checkout
SETTINGS_ORGANISATION = 'nanomol'
SETTINGS_APPLICATION = 'nanomol'


def _settings():
    """The settings store used to remember the last folder."""
    return QtCore.QSettings(SETTINGS_ORGANISATION, SETTINGS_APPLICATION)


def _last_folder():
    """The last folder the user chose, or the home folder."""
    folder = _settings().value('datafile/last_folder', '')
    if folder and os.path.isdir(folder):
        return folder
    return os.path.expanduser('~')


def _remember_folder(path):
    """Remember the folder of a path for the next dialog."""
    _settings().setValue('datafile/last_folder',
                         os.path.dirname(os.path.abspath(path)))


def with_hdf5_suffix(path):
    """
    Add the default suffix when the user did not type an extension.

    Parameters
    ----------
    path : str
        Path returned by the dialog.

    Returns
    -------
    str
        The path, with '.hdf5' appended if it had no extension.
    """
    if os.path.splitext(path)[1]:
        return path
    return path + DEFAULT_SUFFIX


def ask_path(mode='x', parent=None):
    """
    Ask the user for the path of a data file.

    Parameters
    ----------
    mode : str, optional
        'r' opens an existing file; any other value asks for a new one.
    parent : QWidget or None, optional
        Parent of the dialog, so that it stays attached to the application.

    Returns
    -------
    str or None
        The chosen path, or None if the dialog was cancelled.
    """
    folder = _last_folder()
    if mode == 'r':
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            parent, 'Open data file', folder, FILE_FILTER)
    else:
        suggested = os.path.join(folder, '{}{}'.format(date.today(), DEFAULT_SUFFIX))
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            parent, 'New data file', suggested, FILE_FILTER)
    if not path:
        return None
    path = with_hdf5_suffix(path)
    _remember_folder(path)
    return path


def open_datafile(mode='x', parent=None):
    """
    Ask for a path and open it as an hdf5_datafile.

    Parameters
    ----------
    mode : str, optional
        'r' opens an existing file; any other value creates a new one.
    parent : QWidget or None, optional
        Parent of the dialog.

    Returns
    -------
    hdf5_datafile or None
        The open file, or None if the dialog was cancelled.
    """
    path = ask_path(mode, parent)
    if path is None:
        return None
    return open_datafile_at(path, mode)


def open_datafile_at(path, mode='x'):
    """
    Open an already-chosen path as an hdf5_datafile.

    The path is assumed to come from ask_path, whose save dialog already
    confirms the overwrite, so an existing file is opened with mode 'w'
    instead of failing with 'x'.

    Parameters
    ----------
    path : str
        Path chosen by ask_path.
    mode : str, optional
        'x' to create a new file, 'r' to open an existing one.

    Returns
    -------
    hdf5_datafile
        The open file.
    """
    if mode == 'x' and os.path.exists(path):
        mode = 'w'
    return hdf5_datafile(path, mode=mode)


def open_datafile_or_exit(mode='x', parent=None):
    """
    Same as open_datafile, but stop the script if the dialog is cancelled.

    It is meant for the ``__main__`` blocks: cancelling the dialog is a normal
    way to say "not now", not an error to handle.
    """
    datafile = open_datafile(mode, parent)
    if datafile is None:
        raise SystemExit(0)
    return datafile
