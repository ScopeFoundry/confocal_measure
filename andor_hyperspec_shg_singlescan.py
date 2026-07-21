from confocal_measure.andor_hyperspec_scan import AndorHyperSpec2DScan
import numpy as np


class AndorHyperSpecSHGSingleScan(AndorHyperSpec2DScan):

    name = "andor_hyperspec_shg_singlescan"

    # mechanical offset for horizontal (0 deg) polarization,
    # calibrated against the half-wave plate mount
    POL_START_POS = 11.7

    def setup(self):
        AndorHyperSpec2DScan.setup(self)

        self.settings.New('Polarization_angle', dtype=float, unit='deg',
                           initial=0.0, vmin=0.0, vmax=359.999)

        self.settings.New('Live_map_start_nm', dtype=float, unit='nm', initial=380.0)
        self.settings.New('Live_map_end_nm', dtype=float, unit='nm', initial=420.0)

        # recompute the live display map when the integration range changes,
        # without needing to rerun the scan
        self.settings.Live_map_start_nm.add_listener(self.recompute_display_image_map)
        self.settings.Live_map_end_nm.add_listener(self.recompute_display_image_map)

    def scan_specific_setup(self):
        AndorHyperSpec2DScan.scan_specific_setup(self)

        self.rot_stage_hw = self.app.hardware['elliptec']

        # add a small panel with the new settings to this measurement's UI
        extra_ui = self.settings.New_UI(include=['Polarization_angle', 'Live_map_start_nm', 'Live_map_end_nm'])
        self.ui.device_details_layout.addWidget(extra_ui)

    def pre_scan_setup(self):
        AndorHyperSpec2DScan.pre_scan_setup(self)

        angle = self.settings['Polarization_angle']
        # NOTE: half-wave plate rotates polarization by 2x its physical angle
        self.rot_stage_hw.settings['position'] = (self.POL_START_POS + (angle / 2)) % 360

    def collect_pixel(self, pixel_num, k, j, i):
        AndorHyperSpec2DScan.collect_pixel(self, pixel_num, k, j, i)

        wl_lo = min(self.settings['Live_map_start_nm'], self.settings['Live_map_end_nm'])
        wl_hi = max(self.settings['Live_map_start_nm'], self.settings['Live_map_end_nm'])
        wl_mask = (self.wls >= wl_lo) & (self.wls <= wl_hi)
        self.display_image_map[k, j, i] = self.spec_map[k, j, i, wl_mask].sum()

    def recompute_display_image_map(self):
        if hasattr(self, 'spec_map') and hasattr(self, 'wls'):
            wl_lo = min(self.settings['Live_map_start_nm'], self.settings['Live_map_end_nm'])
            wl_hi = max(self.settings['Live_map_start_nm'], self.settings['Live_map_end_nm'])
            wl_mask = (self.wls >= wl_lo) & (self.wls <= wl_hi)
            self.display_image_map[:] = self.spec_map[..., wl_mask].sum(axis=-1)