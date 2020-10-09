from ScopeFoundry import Measurement, BaseMicroscopeApp
from ScopeFoundry.helper_funcs import load_qt_ui_file, sibling_path
import numpy as np
import pyqtgraph as pg
import time
from ScopeFoundry import h5_io

            
class SurveyScanMap(Measurement):
    
    name = 'survey_scan'
    
    
    def setup(self):
        
        img_scale = self.settings.New("img_scale", dtype=float, unit='um', initial=630.)
        #img_scale.add_listener(self.on_new_img_scale)
        
#         lq = self.settings.New("img_opacity", unit="%", dtype=int, initial=100, vmin=0, vmax=100)
#         #lq.add_listener(self.on_new_img_opacity)
# 
#         lq = self.settings.New("edge_fade", unit="%", dtype=int, initial=10, vmin=0, vmax=100)
#         lq.add_listener(self.on_new_edge_fade)


        self.settings.New("center_x", dtype=float, unit='%', initial=50)
        self.settings.New("center_y", dtype=float, unit='%', initial=50)
        

        self.settings.New("x0", dtype=float, unit="um", initial=-1000)
        self.settings.New("x1", dtype=float, unit="um", initial=+1000)
        self.settings.New("y0", dtype=float, unit="um", initial=-1000)
        self.settings.New("y1", dtype=float, unit="um", initial=+1000)

        self.settings.New("speed", dtype=float, unit='um/s', initial=1000)


        self.settings.New("camera_exposure", dtype=float, unit="s", spinbox_decimals=4, initial=10e-3)

    def setup_figure(self):
        
        self.ui = load_qt_ui_file(sibling_path(__file__, "tiled_large_area_map.ui"))
        
        self.app.hardware['toupcam'].settings.connected.connect_to_widget(self.ui.camera_connect_checkBox)
        #self.ui.clear_all_pushButton.clicked.connect(self.clear_snaps)
        self.settings.activation.connect_to_widget(self.ui.run_checkBox)
        #self.ui.snap_pushButton.clicked.connect(self.snap)
        
        
        
        self.graph_layout = self.ui.graph_layout
        self.plot = self.graph_layout.addPlot()
        #self.img_item = pg.ImageItem()
        #self.plot.addItem(self.img_item)
        #self.img_item.setZValue(1000)

        self.plot.setAspectLocked(lock=True, ratio=1)
        
        self.pre_run()
        

        
    def pre_run(self):
        self.plot.clear()
        self.img_items = dict()
#         for ij, img_item in self.img_items.items():
#             img_item
        self.current_stage_pos_arrow = pg.ArrowItem()
        self.current_stage_pos_arrow.setZValue(1001)
        self.plot.addItem(self.current_stage_pos_arrow)

        cstage = self.app.hardware['asi_stage']

        cstage.settings.x_position.updated_value.connect(self.update_arrow_pos)
        cstage.settings.y_position.updated_value.connect(self.update_arrow_pos)


        S = self.settings
        x0 = S['x0']
        x1 = S['x1']
        y0 = S['y0']
        y1 = S['y1']

        self.bounds_plotline = self.plot.plot(color='r')
        self.bounds_plotline.setData(
            [x0, x1,x1,x0, x0], [y0, y0, y1, y1,y0]
            )
        
        self.bounds_plotline.setZValue(1002)
        
        self.settings.x0.add_listener(self.on_update_bounds)
        self.settings.x1.add_listener(self.on_update_bounds)
        self.settings.y0.add_listener(self.on_update_bounds)
        self.settings.y1.add_listener(self.on_update_bounds)


    def run(self):
        S = self.settings
        x0 = S['x0']
        x1 = S['x1']
        y0 = S['y0']
        y1 = S['y1']
        
        
        tcam = self.app.hardware['toupcam']
        tcam.settings['connected'] = True
        
        
        #fstage = self.app.hardware['mcl_xyz_stage']
        cstage = self.app.hardware['asi_stage']

        #fstage.settings['connected'] = True
        cstage.settings['connected'] = True
        time.sleep(0.25)

        
        
        tcam.settings['auto_exposure'] = False
        tcam.settings['exposure'] = S['camera_exposure']
        
        
        #self.images = dict()
        self.strip_rects = dict()
        #self.timestamps = dict()
        #self.xys = dict()
        self.image_strips = dict()

        
        # Move to Origin
        cstage.settings['speed_xy'] = 5.0 # Full speed!
        cstage.settings['x_target'] = x0*1e-3
        cstage.settings['y_target'] = y0*1e-3
        t_start = time.time()
        while cstage.is_busy_xy():
            if time.time() - t_start > 10.0:
                print("stage took too long to move to start, fail")
                return

        # Take a snapshot to get pixel size, dimensions and aspect-ratio
        self.clear_image_and_timestamp_fifo()
        time.sleep(0.1)
        ts, self.im = self.pop_image_and_timestamp_fifo()
        self.im = np.flip(self.im.swapaxes(0,1),0)
        self.im_aspect = self.im.shape[1]/self.im.shape[0]
        print("shape", self.im.shape)
        
        scale = self.settings['img_scale'] # um per full frame x
        Nx, Ny, Nchan = self.im.shape
        um_per_px = scale / Nx

        y_step = Ny*um_per_px*0.95 # 5% overlap
        print("y_step", y_step)
        y_array = np.arange(y0, y1, y_step)

        # Define strip size in pixels
        Nx_strip = int(abs(x1-x0) / um_per_px) + Nx
        
        N_strips = len(y_array)
        
        # Setup HDF5 File
        h5file = h5_io.h5_base_file(self.app, measurement=self)
        M = h5_io.h5_create_measurement_group(self, h5file)
        M.create_dataset("image_strips", (N_strips, Nx_strip,Ny,Nchan), dtype=np.uint8)
        M['y_array'] = y_array
        M.create_dataset("strip_rects", (N_strips, 4), dtype=float)
        
        
        try:
            for j,y in enumerate(y_array):
                if self.interrupt_measurement_called:
                    break
                
                self.set_progress(100*(j+0.5)/N_strips)
    
                # Create empty strip image
                img_strip = self.image_strips[j] = np.zeros((Nx_strip,Ny,Nchan), dtype=np.uint8)
                #print("img_strip shape", img_strip.shape)
                
                self.strip_rects[j] =(  
                    x0 - S['center_x']*Nx*um_per_px/100,
                    y  - S['center_y']*Ny*um_per_px/100, 
                    um_per_px*Nx_strip,
                    um_per_px*Ny)
                
                M['strip_rects'][j] = self.strip_rects[j]
    
                #print("strip rect:", self.strip_rects[j])
                
                # Move Y
                cstage.settings['y_target'] = y*1e-3
                t_start = time.time()
                while cstage.is_busy_xy():
                    if time.time() - t_start > 1.0:
                        print("stage took too long to move, fail")
                        break
    
                # Move to start of line at full speed
                cstage.settings['speed_xy'] = 5.0 #mm/s
                cstage.settings['x_target'] = x0*1e-3
                while cstage.is_busy_xy():
                    if time.time() - t_start > 15.0:
                        print("stage took too long to move, fail")
                        break
                # Settle time
                time.sleep(0.5)
    
                    
                # Slow down for stripe scan
                cstage.settings['speed_xy'] = S['speed']/1000. 
                speed = 1e3*cstage.settings['speed_xy'] # um/s
                
                # Dump buffer of old images
                self.clear_image_and_timestamp_fifo()
    
                # Start X-motion
                print("starting line", j," at ", x0, "traveling to", x1)
                cstage.settings['x_target'] = x1*1e-3
                t_start = time.time()
    
                i = 0 # count of images capture in strip
                while cstage.is_busy_xy():
                    ts, self.im = self.pop_image_and_timestamp_fifo()
                    if ts is None:
                        continue
                    self.im = np.flip(self.im.swapaxes(0,1),0)
    
                    #predicted x position:
                    x = x0 + np.sign(x1-x0)*speed*(ts-t_start)                
    
                    ii0 = int( (x - x0) / um_per_px )
                    if not (0 < ii0 < img_strip.shape[0]):
                        continue
    
                    try:
                        clip = 300 #int(Nx*0.25)
                        img_strip[ii0+clip:ii0+Nx-clip,:,:] =\
                            self.im[clip:-clip,:,:]
                    except Exception as err:
                        print("skipping image", i,  err)
                        
                    i+=1
                
                # Copy strip to h5    
                M['image_strips'][j] = self.image_strips[j]
        finally:
            h5file.close()

            
    def update_display(self):
        
        if not hasattr(self, 'img_items'):
            self.img_items = dict()

        for j, img_strip in self.image_strips.items():
            if not j in self.img_items.keys():
                img_item = self.img_items[j] = pg.ImageItem()
                self.plot.addItem(img_item)
            else:
                img_item = self.img_items[j]
            
            img_item.setImage(img_strip)
            img_item.setRect(pg.QtCore.QRectF(*self.strip_rects[j]))

            
    def pop_image_and_timestamp_fifo(self):
        cam = self.app.hardware['toupcam'].cam

        ts, data = cam.pop_image_and_timestamp_fifo()
        if ts == None:
            return None, None
        raw = data.view(np.uint8).reshape(data.shape + (-1,))
        bgr = raw[..., :3]
        return (ts, bgr[..., ::-1])
    
    def clear_image_and_timestamp_fifo(self):
        cam = self.app.hardware['toupcam'].cam
        cam.clear_image_and_timestamp_fifo()


    def get_current_stage_position(self):
        #fstage = self.app.hardware['mcl_xyz_stage']
        cstage = self.app.hardware['asi_stage']
        
        x = 1e3*cstage.settings['x_position']# + fstage.settings['x_position']
        y = 1e3*cstage.settings['y_position']# + fstage.settings['y_position']
        #x = 1e3*cstage.settings['x_target']# + fstage.settings['x_position']
        #y = 1e3*cstage.settings['y_target']# + fstage.settings['y_position']
        return x,y


    def get_current_rect(self, x=None, y=None):
        if x is None:
            x,y = self.get_current_stage_position()
        scale = self.settings['img_scale']
        S = self.settings
        return (x-S['center_x']*scale/100,
                y-S['center_y']*scale*self.im_aspect/100, 
                scale,
                scale*self.im_aspect)
        
        
    def update_arrow_pos(self):
        x,y = self.get_current_stage_position()
        self.current_stage_pos_arrow.setPos(x,y)
        
    def on_update_bounds(self):
        S = self.settings
        x0 = S['x0']
        x1 = S['x1']
        y0 = S['y0']
        y1 = S['y1']

        self.bounds_plotline.setData(
            [x0, x1,x1,x0, x0], [y0, y0, y1, y1,y0]
            )

        
        
            
def edge_fade_img(im, tukey_alpha=0.5):
    """Converts a Ny x Ny x 3 RGB uint image into an
    RGBA image with a Tukey window as the alpha channel
    for fading overlay tiles together.
    tukey_alpha = 0 -->
    tukey_alpha = 1 -->
    """
    Ny, Nx, _ = im.shape
    from scipy.signal import tukey
    alpha_x = tukey(Nx, alpha=tukey_alpha)
    alpha_y = tukey(Ny, alpha=0.8)
    alpha = 255*alpha_x.reshape(1,Nx)*alpha_y.reshape(Ny,1)
    im_alpha = np.dstack((im, alpha.astype(int)))
    return im_alpha



