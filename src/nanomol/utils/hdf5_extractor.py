# -*- coding: utf-8 -*-
"""
Created on Tue Nov 26 10:58:55 2024

@author: deankos
"""

import numpy as np
from PyQt6 import QtWidgets

from nanomol.io.files import open_datafile_or_exit


def main():
    """Ask for a data file and export its measured_I_DS dataset to CSV."""
    app = QtWidgets.QApplication([])
    datafile = open_datafile_or_exit(mode='r')
    try:
        for lv1_group_name in datafile.keys():
            for lv2_group_name in datafile[lv1_group_name].keys():
                for dataset_name in datafile[lv1_group_name][lv2_group_name].keys():
                    if dataset_name == 'measured_I_DS':
                        filename = '{}__{}__{}.csv'.format(lv1_group_name, lv2_group_name, dataset_name)
                        data = np.array(datafile[lv1_group_name][lv2_group_name][dataset_name])
                        np.savetxt(filename, np.transpose(data))

        filename = '{}__{}__{}.csv'.format(lv1_group_name, lv2_group_name, 'calculated_V_GS')
        data = np.array(datafile[lv1_group_name][lv2_group_name]['calculated_V_GS'])
        np.savetxt(filename, np.transpose(data))
    finally:
        datafile.close()
        app.quit()


if __name__ == '__main__':
    main()
