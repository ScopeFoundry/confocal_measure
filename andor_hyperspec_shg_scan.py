from confocal_measure.andor_hyperspec_scan import AndorHyperSpec2DScan
from ScopeFoundryHW.mcl_stage.mcl_stage_slowscan import MCLStage2DSlowScan
import numpy as np


class AndorHyperSpecSHGScan(AndorHyperSpec2DScan):

    name = "andor_hyperspec_shg_scan"

    # mechanical offset for horizontal (0 deg) polarization,
    # calibrated against the half-wave plate mount
    POL_START_POS = 11.7

    def setup(self):
        AndorHyperSpec2DScan.setup(self)

        self.theta_range = self.settings.New_Range('theta', dtype=float,
                                                    include_center_span=True,
                                                    unit='deg',
                                                    initials=[0.0, 180.0, 5])

        self.settings.New('Live_view_start_wl', dtype=float, unit='nm', initial=380.0)
        self.settings.New('Live_view_end_wl', dtype=float, unit='nm', initial=420.0)

        self.settings.Live_view_start_wl.add_listener(self.recompute_display_image_map)
        self.settings.Live_view_end_wl.add_listener(self.recompute_display_image_map)

    def scan_specific_setup(self):
        AndorHyperSpec2DScan.scan_specific_setup(self)

        self.rot_stage_hw = self.app.hardware['elliptec']

        extra_ui = self.settings.New_UI(include=[
            'theta_min', 'theta_max', 'theta_step', 'theta_num', 'Live_view_start_wl', 'Live_view_end_wl'])
            # 'Pol_start_angle', 'Pol_end_angle', 'Pol_steps', 'Live_view_start_wl', 'Live_view_end_wl'])
        self.ui.device_details_layout.addWidget(extra_ui)

    def pre_scan_setup(self):
        AndorHyperSpec2DScan.pre_scan_setup(self)
        self.theta_array = self.theta_range.array

    def collect_pixel(self, pixel_num, k, j, i):
        # Move stage to the current scan position
        MCLStage2DSlowScan.collect_pixel(self, pixel_num, k, j, i)

        self.andor_ccd_readout.settings['continuous'] = False
        self.andor_ccd_readout.settings['save_h5'] = False

        for ang_idx, theta in enumerate(self.theta_array):
            if self.interrupt_measurement_called:
                break

            # NOTE: HWP rotates polarization by 2x its physical angle
            self.rot_stage_hw.settings['position'] = (self.POL_START_POS + theta / 2) % 360

            self.start_nested_measure_and_wait(self.andor_ccd_readout, nested_interrupt=False)

            if pixel_num == 0 and ang_idx == 0:
                self.log.info("pixel 0, angle 0: creating data arrays")
                n_angles = len(self.theta_array)
                nwl = len(self.andor_ccd_readout.spectra_data)
                spec_map_shape = self.scan_shape + (n_angles, nwl)
                print(f'spec map shape: {spec_map_shape}')

                self.spec_map = np.zeros(spec_map_shape, dtype=float)
                self.spec_map_h5 = self.h5_meas_group.create_dataset(
                    'spec_map', spec_map_shape, dtype=float)

                self.wls = np.array(self.andor_ccd_readout.wls)
                self.h5_meas_group['wls'] = self.wls
                self.h5_meas_group['theta_array'] = self.theta_array

            self.spec_map[k, j, i, ang_idx, :] = self.andor_ccd_readout.spectra_data

            if self.settings['save_h5']:
                self.spec_map_h5[k, j, i, ang_idx, :] = self.andor_ccd_readout.spectra_data

        # Update display: sum over all angles and wl range
        if hasattr(self, 'wls'):
            wl_lo = min(self.settings['Live_view_start_wl'], self.settings['Live_view_end_wl'])
            wl_hi = max(self.settings['Live_view_start_wl'], self.settings['Live_view_end_wl'])
            wl_mask = (self.wls >= wl_lo) & (self.wls <= wl_hi)
            self.display_image_map[k, j, i] = self.spec_map[k, j, i, :, :][:, wl_mask].sum()

    def recompute_display_image_map(self):
        if hasattr(self, 'spec_map') and hasattr(self, 'wls'):
            wl_lo = min(self.settings['Live_view_start_wl'], self.settings['Live_view_end_wl'])
            wl_hi = max(self.settings['Live_view_start_wl'], self.settings['Live_view_end_wl'])
            wl_mask = (self.wls >= wl_lo) & (self.wls <= wl_hi)
            # sum over both angle and wavelength axes
            self.display_image_map[:] = self.spec_map[..., wl_mask].sum(axis=(-2, -1))
