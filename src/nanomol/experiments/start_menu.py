# -*- coding: utf-8 -*-
"""
Start menu: single entry point for the Nanomol Keithley driver.

Created on Tue Nov 17 2026

@author: davidil98

The start menu is the window that a lab member opens. It asks for the name of
the experiment file, shows whether the Keithley is reachable, and opens the
four windows of a measurement session:

- transistor output/transfer curves
- current over time
- the Keithley settings
- the HDF5 data viewer

The window is the only owner of the session: it opens the Keithley and the data
file, and it is the only place that closes them. The tool windows share them,
so they can be closed and reopened without stopping the session.

The window follows the conventions of the rest of the repository: the interface
is in start_menu.ui, designed in Qt Designer, and loaded at runtime with
uic.loadUi(). Widgets are accessed by their objectName, so the name of a widget
in the .ui is the name used here.
"""

import os
import sys

from PyQt6 import QtWidgets, uic

from nanomol.io import files


class start_menu(QtWidgets.QMainWindow):
    """
    Landing window: name the experiment, see what is connected, launch the tools.

    The window can be opened without any instrument connected: the interface can
    be tried out without a Keithley on the bench, and the Launch button reports
    it instead of raising.
    """

    def __init__(self, session=None):
        """
        Parameters
        ----------
        session : LabSession or None, optional
            Registry of the instruments, used to open the Keithley. None means
            that no instrument is used and the tools are opened without one.
        """
        super().__init__()
        self.session = session
        # the session is owned by this window: the data file, the Keithley and
        # the tool windows are opened on launch and kept here
        self._datafile = None
        self._smu = None
        self._windows = {}

        ui_path = os.path.join(os.path.dirname(__file__), 'start_menu.ui')
        uic.loadUi(ui_path, self)

        self.setWindowTitle("Nanomol Keithley Driver")

        self.browse_pushbutton.clicked.connect(self.browse_experiment_file)
        self.launch_pushbutton.clicked.connect(self.launch)
        self.window_pushbutton.clicked.connect(self.show_window_menu)
        self.scan_pushbutton.clicked.connect(self.scan_resources)

        self.refresh_status()

    # ------------------------------------------------------------------ status

    def refresh_status(self):
        """
        Show which instruments are reachable.

        Nothing is checked on startup: connecting to an instrument blocks the
        interface. The check happens when Launch is pressed.
        """
        self._set_status(self.status_smu_label, "not checked")

    def _set_status(self, label, state):
        """
        Set the state of an equipment line, keeping the name of the equipment.

        Parameters
        ----------
        label : QLabel
            The label to update.
        state : str
            The state to show: "connected", "not available", ...
        """
        name = label.text().split(':')[0].strip()
        label.setText("{}: {}".format(name, state))

    def scan_resources(self):
        """
        Detect the connected instruments and save the Keithley address.

        The VISA resources that pyvisa can see are offered in a list; choosing
        one writes it to the config file, so the next Launch connects to it.
        """
        if self.session is None:
            self.statusBar().showMessage("No session configured")
            return
        resources = self.session.list_resources()
        if not resources:
            QtWidgets.QMessageBox.information(self, "Nanomol Keithley Driver",
                                              "No instruments found on the system.")
            return
        address, ok = QtWidgets.QInputDialog.getItem(
            self, "Select the Keithley",
            "Detected instruments. The selected one is saved to the config:",
            resources, 0, False)
        if not ok or not address:
            return
        self.session.save_smu_address(address)
        self._set_status(self.status_smu_label, "address saved")
        self.statusBar().showMessage("Saved: {}".format(address))

    # -------------------------------------------------------- experiment file

    def browse_experiment_file(self):
        """
        Ask for the name of a new experiment file.

        The save dialog of nanomol.io.files is used, so the file is created,
        never opened: for now the driver always writes a new file. The path is
        only stored here; the file itself is created when Launch is pressed.
        """
        path = files.ask_path(mode='x', parent=self)
        if path:
            self.experiment_file_lineEdit.setText(path)

    def _experiment_file(self):
        """ The path in the experiment file field, or None if it is empty. """
        text = self.experiment_file_lineEdit.text().strip()
        return None if text in ("", "None") else text

    # ------------------------------------------------------------------ launch

    def launch(self):
        """ Open the Keithley and the data file, and show the four tool windows. """
        filename = self._experiment_file()
        if filename is None:
            QtWidgets.QMessageBox.warning(self, "Nanomol Keithley Driver",
                                          "Choose an experiment file first.")
            return

        # check the Keithley now, not at startup: this is the moment a
        # connection is needed, and the check must not crash the window
        smu = self.session.smu() if self.session is not None else None
        if smu is None:
            self._set_status(self.status_smu_label, "not available")
            QtWidgets.QMessageBox.warning(self, "Nanomol Keithley Driver",
                                          "The Keithley is not reachable.")
            return
        self._set_status(self.status_smu_label, "connected")

        try:
            self._datafile = files.open_datafile_at(filename, mode='x')
        except OSError as exception:
            QtWidgets.QMessageBox.warning(self, "Nanomol Keithley Driver",
                                          "Could not create {}:\n{}".format(filename, exception))
            return

        self._smu = smu
        self._open_windows()

        self.state_value_label.setText("Experiment running")
        self.experiment_file_lineEdit.setEnabled(False)
        self.browse_pushbutton.setEnabled(False)
        self.launch_pushbutton.setEnabled(False)

    def _open_windows(self):
        """ Create the four tool windows of the session and show them. """
        from nanomol.experiments.transistor_output_transfer import transistor_output_transfer
        from nanomol.experiments.current_vs_time import current_vs_time
        from nanomol.instruments.keithley_2600A import keithley_2600A_ui
        from nanomol.utils.hdf5_viewer import hdf5_viewer

        windows = {
            'output/transfer': transistor_output_transfer(self._datafile, self._smu),
            'current vs time': current_vs_time(self._datafile, self._smu),
            'keithley settings': keithley_2600A_ui(self._smu),
            'data viewer': hdf5_viewer(self._datafile),
        }
        for name, window in windows.items():
            window.show()
        self._windows.update(windows)

    # ----------------------------------------------------------------- windows

    def show_window_menu(self):
        """
        Reopen a tool window that has been closed.

        The windows stay alive while the session runs, so showing them again is
        enough; they are never recreated, because that would open the Keithley
        and the data file a second time.
        """
        if not self._windows:
            self.statusBar().showMessage("No windows open yet")
            return
        menu = QtWidgets.QMenu(self)
        actions = {}
        for name, window in self._windows.items():
            actions[menu.addAction(name)] = window
        chosen = menu.exec(self.window_pushbutton.mapToGlobal(
            self.window_pushbutton.rect().bottomLeft()))
        if chosen is not None:
            actions[chosen].show()

    # ----------------------------------------------------------------- closing

    def closeEvent(self, event):
        """
        The session must not end by accident: always ask before closing.

        Confirming closes the tool windows, the data file and the instruments.
        """
        reply = QtWidgets.QMessageBox.question(
            self, "Nanomol Keithley Driver",
            "Close the session and shut down the instruments?")
        if reply != QtWidgets.QMessageBox.StandardButton.Yes:
            event.ignore()
            return
        for window in self._windows.values():
            window.close()
        if self._datafile is not None:
            try:
                self._datafile.close()
            except Exception:
                pass
        if self.session is not None:
            self.session.close()
        event.accept()


def main():
    """ Entry point of the "nanomol" command. """
    from nanomol.utils.lab_session import LabSession
    app = QtWidgets.QApplication(sys.argv)
    session = LabSession.from_file()
    window = start_menu(session)
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
