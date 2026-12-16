# -*- coding: utf-8 -*-
"""
Created on Thu Jun 15 10:24:22 2023

@author: deankos
"""

import numpy as np
import h5py
import time
import threading

class hdf5_datafile(h5py.File):

    def __init__(self, path, mode='r'):
        """
        Parameters
        ----------
        path : str or os.PathLike
            Path of the HDF5 file. Choosing it is the job of the UI layer
            (nanomol.io.files), so the object can also be created from a script
            or a test without opening a window.
        mode: str
            r: read only, file must exist
            r+: read/write, file must exist
            w: create file, truncate if exists
            w- or x: Create file, fail if exists
            a: read/write if exists, create otherwise
        """
        super().__init__(name=path, mode=mode)
        # the file is shared: the measurement thread writes it while the viewer
        # reads it from the main thread. h5py is not thread safe, so every access
        # must hold this lock. Use "with datafile.lock:" around a sequence of
        # operations that must not be interrupted.
        self.lock = threading.RLock()

    def is_open(self):
        """Whether the underlying HDF5 file is still open."""
        return bool(self.id.valid)

    def close(self):
        """Close the file. Closing it twice is not an error."""
        with self.lock:
            if self.is_open():
                super().close()

    def flush(self):
        with self.lock:
            super().flush()


    def get_unique_group_name(self, parent_group, basename='group', max_N=1000):
        """
        Find unique child group name within given parent group

        Parameters
        parent_group : h5py group or datafile
            group within which the unique name is to be found. Pass datafile if this is the root group.
        basename : str, optional
            basename for new group name. Default is 'group'.
        max_N : int, optional
            expected maximum number of groups with same basename within parent_group. Default is 1000.
            Automatically incremented if max_N is reached without finding unique name.

        Returns
        unique_name : str
            unique group name within parent_group
        """
        with self.lock:
            counter = 0
            N_digits = int(np.log10(max_N))
            while counter < max_N:
                name_hint = '{}_{:0{}d}'.format(basename, counter, N_digits)
                if name_hint not in parent_group:
                    unique_name = name_hint
                    return unique_name
                counter += 1
            else:
                self.get_unique_group_name(parent_group, basename=basename, max_N=max_N*10)


    def get_unique_dataset_name(self, parent_group, basename='measurement', max_N=1000):
        """
        Find unique dataset name within given parent group

        Parameters
        parent_group : h5py group or datafile
            group within which the unique name is to be found. Pass datafile if this is the root group.
        basename : str, optional
            basename for new dataset name. Default is 'measurement'.
        max_N : int, optional
            expected maximum number of datasets with same basename within parent_group. Default is 1000.
            Automatically incremented if max_N is reached without finding unique name.

        Returns
        unique_name : str
            unique dataset name within parent_group
        """
        with self.lock:
            counter = 0
            N_digits = int(np.log10(max_N))
            while counter < max_N:
                name_hint = '{}_{:0{}d}'.format(basename, counter, N_digits)
                if name_hint not in parent_group:
                    unique_name = name_hint
                    return unique_name
                counter += 1
            else:
                self.get_unique_dataset_name(parent_group, basename=basename, max_N=max_N*10)

    def timestamp(self):
        """
        Returns
        timestamp : str
            timestamp with date and time down to seconds
        """
        return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time()) )


if __name__ == '__main__' :

    import sys

    myDatafile = hdf5_datafile(sys.argv[1], mode='r')
    print(myDatafile.filename)
    myDatafile.close()
