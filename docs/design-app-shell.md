# One file, one tool: the app shell for the lab

## Purpose

This document describes the first version of the application shell. It started
as a draft for an upstream issue; after talking with Dean, the fork is the place
where this is built, so the text is kept here as the design reference instead of
as a request for approval.

The goal is not a rewrite. It is a small shell around the windows that already
exist, so that a lab session has a beginning and an end: one file, one tool
(rather, one process), and a clean open and close. The core of the measurement
code stays as it is; I have no intention of reinventing the wheel.

## What bites us today, and what to do about it

1. **The file is chosen inside the data file object.** `hdf5_datafile.__init__`
   (`utils/hdf5_datafile.py:12-37`) creates a Tk window, hides it, and runs a
   file dialog. That means the file does not exist until some window asks for
   it, the dialog is a separate application window that does not belong to the
   UI, and any script that wants a datafile has to click through it. Most of
   the bench machines are Windows, so the dialog also does not look like the
   rest of the app.
   *Fix:* the constructor takes a path (`hdf5_datafile(path, mode)`), and the
   choice moves to a Qt `QFileDialog` in the launcher. The `__main__` blocks
   get a small helper so they keep working.

2. **The file is closed by whoever holds it.** `shutdown()` calls
   `self.datafile.close()` in `current_vs_time.py:221`,
   `transistor_output_transfer.py:338` and `transistor_transfer.py:472`. Since
   `experiment_launcher.py` shares one file between windows, the first "shut
   down" leaves the others writing to a closed file.
   *Fix:* the file has a single owner (the shell). The windows receive it and
   never close it. The "shut down" button becomes "stop and release the
   instruments", if it stays at all.

3. **Closing a window does not stop the measurement.** Only
   `experiment_planner.py` has a `closeEvent`. If you close a measurement
   window mid-sweep, the thread keeps running and writes to a file that may
   already be gone. It is also the easiest way to leave an output on without
   noticing.
   *Fix:* a small contract for the measurement windows (`is_measuring()`,
   `stop_and_wait()`) and a close guard: stop, join, turn the outputs off,
   flush, close. In that order, and in a `try/finally`.

4. **Two windows for the same thing.** `transistor_output_transfer` already has
   `output` and `transfer` modes (`:251-256`). `transistor_transfer` is a second
   implementation of the transfer case, with an extra buffer path that writes a
   different set of dataset names. There are also three launchers:
   `experiment_launcher`, `experiment_launcher_LED` and the `start_menu`
   prototype.
   *Fix:* the two-mode window becomes the "Curves" tool. `transistor_transfer`
   stays only for `transistor_laser_scan` until that one is ported. The dataset
   names are a separate decision because they are the contract with the
   analysis repos.

5. **Imports depend on the folder name.** The `nanomol.` prefix only resolves if
   the clone is called `nanomol` and its parent is on `PYTHONPATH`. Clone it as
   `nanomol-fork` and every module breaks.
   *Fix:* `src/nanomol/` and `pip install -e .`. This is done and needs no
   measurement changes: it was a `git mv`, a `pyproject.toml` and a few entry
   points.

## What already works

- `pip install -e .` makes `import nanomol` work from any folder and any clone
  name.
- `nanomol` opens the launcher; `nanomol-transfer`, `nanomol-output` and
  `nanomol-timeseries` open the tools directly;
  `python -m nanomol.experiments.<module>` works too.
- The `.ui` and `.ino` files are package data, so the wheel keeps them (19 and
  5). That is what a future `.exe` will need.
- Tests run without hardware: 27 passed, 3 skipped. There were no tests in the
  upstream repo, so the fork adds a fake SMU and a check that the names in the
  `.ui` match the ones the `.py` uses.

The first launcher prototype is also in the fork, and it taught what not to do:
it keeps every window alive, and its "more tools" menu was never wired
properly. It is replaced, not extended.

## Design

A single window, with the file in the header and the tools in the central area:

```
no file ──[new / open]──> file open ──[tool]──> tool open ──[start]──> measuring
   ^                          ^                     │                     │
   │                          └────[stop / close]───┴─────────────────────┘
   └──────────────────────[close file]───────────────────────────────────┘
```

The rules are the ones a lab session needs:

- one file at a time, owned by the shell; the tools never close it;
- the file name is always visible; the tool buttons stay disabled until there
  is a file;
- one tool at a time, embedded in a `QStackedWidget`, so the rule is structural
  and not a list of windows to remember;
- to open another file, close the tool first;
- closing stops the thread, joins it, turns the outputs off, flushes and closes;
- a settings dialog for the ports (VISA resources and serial ports) and the
  Keithley channel settings, reusing `keithley_2600A.ui`.

Everything the user reads is in English, like the existing tool windows.

## Scope of the first version

Two tools: "Curves" (the existing output/transfer window) and "I vs t". The
settings dialog. Nothing else.

LED, shutters, multiplexer, planner, laser scan and viewers stay as
`python -m` entry points until the core is stable. `services/` extraction,
dataset-name unification, LED unification and the hygiene cleanup are explicitly
after the demo.

## Work breakdown

1. `hdf5_datafile(path, mode)`, without tkinter, with an idempotent close.
2. Qt file dialogs: `.hdf5`, last folder remembered, a sensible default name.
3. The close contract for the measurement windows.
4. `ExperimentSession`: owns the file and the instruments, enforces the state
   machine, plus the settings dialog.
5. The shell: header, stacked pages, wiring for the two tools.
6. Tests with the fake SMU and a temporary HDF5 file.

Each step is small enough to review on its own, and none touches the
measurement maths.

## Acceptance: the lab demo

Without editing source:

1. open `nanomol`, create a file, see the path in the header;
2. run a transfer curve and stop it in the middle of the sweep;
3. check that the outputs are off at the instrument, not just that the thread
   stopped;
4. switch to I vs t on the same file, run for a minute, stop;
5. close the file and the app;
6. open the file in the HDF5 viewer: both measurements are there and readable;
7. with a tool open, try to open a second file: the app refuses and says what
   to close first.

If all seven pass without a traceback, the shell does its job.

## Decisions already taken

- One window with a stacked central page, not separate windows per tool.
- "Curves" is `transistor_output_transfer`; `transistor_transfer` is kept for
  `transistor_laser_scan`.
- The dataset names are not changed in this version.
- `develop` is promoted to `main` only after the integration is finished and
  the demo has passed; the release is tagged then.
