from ScopeFoundry.base_app import BaseMicroscopeApp
from confocal_measure.survey_scan_map import SurveyScanMap, SurveyScanMapCalib

class SurveyScanApp(BaseMicroscopeApp):
    
    name = 'survey_scan_app'
    
    def setup(self):
        
        from ScopeFoundryHW.asi_stage.asi_stage_hw import ASIStageHW
        asi_stage = self.add_hardware(ASIStageHW(self,invert_x=False, invert_y = False))
        from ScopeFoundryHW.asi_stage.asi_stage_control_measure import ASIStageControlMeasure
        asi_control = self.add_measurement(ASIStageControlMeasure(self))
        
        asi_stage.settings['port'] = "COM1"

        from ScopeFoundryHW.toupcam import  ToupCamHW, ToupCamLiveMeasure
        self.add_hardware(ToupCamHW(self))
        self.add_measurement(ToupCamLiveMeasure(self))
        
        
        from ScopeFoundryHW.flircam import FlirCamHW, FlirCamLiveMeasure
        self.add_hardware(FlirCamHW(self))
        self.add_measurement(FlirCamLiveMeasure(self))

        from ScopeFoundryHW.genicam import GenICamHW, GenICamLiveMeasure
        self.add_hardware(GenICamHW(self))
        self.add_measurement(GenICamLiveMeasure(self))
        
        
        self.add_measurement(SurveyScanMap(self))
        self.add_measurement(SurveyScanMapCalib(self))


if __name__ == '__main__':
    import sys
    app = SurveyScanApp(sys.argv)
    #app.tile_layout()
    sys.exit(app.exec_())