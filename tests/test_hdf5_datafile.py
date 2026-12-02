# -*- coding: utf-8 -*-
"""Tests of the HDF5 data file and the file dialog helpers."""

import pytest

from nanomol.io import files
from nanomol.utils.hdf5_datafile import hdf5_datafile


def test_create_write_and_read(tmp_path):
    """A file created with mode 'x' can be written and read back."""
    path = tmp_path / 'measurement.hdf5'
    datafile = hdf5_datafile(path, mode='x')
    curve = datafile.create_group('curve_000')
    curve.create_dataset('measured_V_GS', data=[0.0, 0.5, 1.0])
    datafile.close()

    reopened = hdf5_datafile(path, mode='r')
    assert list(reopened['curve_000']['measured_V_GS']) == [0.0, 0.5, 1.0]
    reopened.close()


def test_close_is_idempotent(tmp_path):
    """Closing a data file twice is not an error."""
    datafile = hdf5_datafile(tmp_path / 'a.hdf5', mode='x')
    assert datafile.is_open()
    datafile.close()
    assert not datafile.is_open()
    datafile.close()


def test_create_fails_if_the_file_exists(tmp_path):
    """Mode 'x' keeps the semantics of h5py: it does not truncate."""
    path = tmp_path / 'a.hdf5'
    hdf5_datafile(path, mode='x').close()
    with pytest.raises(OSError):
        hdf5_datafile(path, mode='x')


def test_read_fails_if_the_file_does_not_exist(tmp_path):
    with pytest.raises(OSError):
        hdf5_datafile(tmp_path / 'missing.hdf5', mode='r')


def test_suffix_is_added_only_when_missing():
    assert files.with_hdf5_suffix('run') == 'run.hdf5'
    assert files.with_hdf5_suffix('run.h5') == 'run.h5'
    assert files.with_hdf5_suffix('run.hdf5') == 'run.hdf5'


def _choose_save_path(monkeypatch, tmp_path, path):
    """Make the save dialog return a path without opening a window."""
    monkeypatch.setattr(files, '_last_folder', lambda: str(tmp_path))
    monkeypatch.setattr(files, '_remember_folder', lambda chosen: None)
    monkeypatch.setattr(
        files.QtWidgets.QFileDialog, 'getSaveFileName',
        staticmethod(lambda *args, **kwargs: (str(path), '')))


def test_open_datafile_uses_the_chosen_path(monkeypatch, tmp_path):
    target = tmp_path / 'chosen.hdf5'
    _choose_save_path(monkeypatch, tmp_path, target)

    datafile = files.open_datafile(mode='x')
    assert datafile is not None
    assert str(datafile.filename) == str(target)
    assert datafile.is_open()
    datafile.close()


def test_open_datafile_overwrites_after_confirmation(monkeypatch, tmp_path):
    """The dialog already asked; an existing file is opened with 'w'."""
    target = tmp_path / 'chosen.hdf5'
    hdf5_datafile(target, mode='x').close()
    _choose_save_path(monkeypatch, tmp_path, target)

    datafile = files.open_datafile(mode='x')
    assert datafile is not None
    assert datafile.is_open()
    datafile.close()


def test_cancelled_dialog_returns_none(monkeypatch, tmp_path):
    monkeypatch.setattr(files, '_last_folder', lambda: str(tmp_path))
    monkeypatch.setattr(files, '_remember_folder', lambda chosen: None)
    monkeypatch.setattr(
        files.QtWidgets.QFileDialog, 'getSaveFileName',
        staticmethod(lambda *args, **kwargs: ('', '')))

    assert files.open_datafile(mode='x') is None


def test_cancelled_dialog_stops_a_script(monkeypatch, tmp_path):
    monkeypatch.setattr(files, '_last_folder', lambda: str(tmp_path))
    monkeypatch.setattr(files, '_remember_folder', lambda chosen: None)
    monkeypatch.setattr(
        files.QtWidgets.QFileDialog, 'getSaveFileName',
        staticmethod(lambda *args, **kwargs: ('', '')))

    with pytest.raises(SystemExit):
        files.open_datafile_or_exit(mode='x')
