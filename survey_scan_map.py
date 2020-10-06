from ScopeFoundry import Measurement, BaseMicroscopeApp
from ScopeFoundry.helper_funcs import load_qt_ui_file, sibling_path
import numpy as np
import pyqtgraph as pg
import time

class SurveyScanStepMap(Measurement):
    
    name = 'survey_scan_step'
    
    
    def setup(self):
        
        img_scale = self.settings.New("img_scale", dtype=float, unit='um', initial=50.)
        #img_scale.add_listener(self.on_new_img_scale)
        
        lq = self.settings.New("img_opacity", unit="%", dtype=int, initial=100, vmin=0, vmax=100)
        #lq.add_listener(self.on_new_img_opacity)

        lq = self.settings.New("edge_fade", unit="%", dtype=int, initial=10, vmin=0, vmax=100)
        #lq.add_listener(self.on_new_edge_fade)

        

        self.settings.New("center_x", dtype=float, unit='%', initial=50)
        self.settings.New("center_y", dtype=float, unit='%', initial=50)
        

    def setup_figure(self):
        
        self.ui = load_qt_ui_file(sibling_path(__file__, "tiled_large_area_map.ui"))
        
        self.app.hardware['toupcam'].settings.connected.connect_to_widget(self.ui.camera_connect_checkBox)
        #self.ui.clear_all_pushButton.clicked.connect(self.clear_snaps)
        self.settings.activation.connect_to_widget(self.ui.run_checkBox)
        #self.ui.snap_pushButton.clicked.connect(self.snap)
        
        
        
        self.graph_layout = self.ui.graph_layout
        self.plot = self.graph_layout.addPlot()
        self.img_item = pg.ImageItem()
        self.plot.addItem(self.img_item)
        #self.img_item.setZValue(1000)

        self.plot.setAspectLocked(lock=True, ratio=1)
                
    def run(self):
        
        
        tcam = self.app.hardware['toupcam']
        tcam.settings['connected'] = True
        
        
        #fstage = self.app.hardware['mcl_xyz_stage']
        cstage = self.app.hardware['asi_stage']

        #fstage.settings['connected'] = True
        cstage.settings['connected'] = True
        
        self.images = dict()
        self.rects = dict()
        
        for j in range(10):
            print("y_target", cstage.settings['y_target'])            
            cstage.settings['y_target'] += (0.3*4/3)
            t_start = time.time()
            while cstage.is_busy_xy():
                #print("busy moving...")
                if time.time() - t_start > 1.0:
                    print("stage took too long to move, fail")
                    break

            for i in range(10):
                
                if self.interrupt_measurement_called:
                    break
                
                step = [+0.3, -0.3][j %2 == 0]
                cstage.settings['x_target'] += step
                t_start = time.time()
                while cstage.is_busy_xy():
                    #print("busy moving...")
                    if time.time() - t_start > 1.0:
                        print("stage took too long to move, fail")
                        break
                time.sleep(0.2)
                
                self.im = np.array(self.get_rgb_image())
                self.im = np.flip(self.im.swapaxes(0,1),0)
                self.im_aspect = self.im.shape[1]/self.im.shape[0]
                
                ij = (i,j)
                self.images[ij] = self.im.copy()
                self.rects[ij] = self.get_current_rect()
    
                print(i, cstage.settings['x_target'], "dt=", time.time() - t_start)

            
    def update_display(self):
        
        if not hasattr(self, 'img_items'):
            self.img_items = dict()
        
        for ij, img in self.images.items():
            i, j = ij
            if not ij in self.img_items.keys():
                img_item = self.img_items[ij] = pg.ImageItem()
                self.plot.addItem(img_item)
            else:
                img_item = self.img_items[ij]
            img_item.setImage(img)
            img_item.setRect(pg.QtCore.QRectF(*self.rects[ij]))
            #img_item.setRect(pg.QtCore.QRectF(*rect))
         
#        self.img_item.setImage(self.im.copy())
#        self.img_item.setRect(pg.QtCore.QRectF(0,1,1,1))
            
    def get_rgb_image(self):
        cam = self.app.hardware['toupcam'].cam

        data = cam.get_image_data()
        raw = data.view(np.uint8).reshape(data.shape + (-1,))
        bgr = raw[..., :3]
        return bgr[..., ::-1]

    def get_current_stage_position(self):
        #fstage = self.app.hardware['mcl_xyz_stage']
        cstage = self.app.hardware['asi_stage']
        
        x = 1e3*cstage.settings['x_position']# + fstage.settings['x_position']
        y = 1e3*cstage.settings['y_position']# + fstage.settings['y_position']
        x = 1e3*cstage.settings['x_target']# + fstage.settings['x_position']
        y = 1e3*cstage.settings['y_target']# + fstage.settings['y_position']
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

class SurveyScanMap1(Measurement):
    
    name = 'survey_scan1'
    
    
    def setup(self):
        
        img_scale = self.settings.New("img_scale", dtype=float, unit='um', initial=500.)
        img_scale.add_listener(self.on_new_img_scale)
        
        lq = self.settings.New("img_opacity", unit="%", dtype=int, initial=100, vmin=0, vmax=100)
        #lq.add_listener(self.on_new_img_opacity)

        lq = self.settings.New("edge_fade", unit="%", dtype=int, initial=10, vmin=0, vmax=100)
        lq.add_listener(self.on_new_edge_fade)

        

        self.settings.New("center_x", dtype=float, unit='%', initial=50)
        self.settings.New("center_y", dtype=float, unit='%', initial=50)
        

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
        
    def pre_run(self):
        self.plot.clear()
        self.img_items = dict()
#         for ij, img_item in self.img_items.items():
#             img_item
                
    def run(self):
        
        
        tcam = self.app.hardware['toupcam']
        tcam.settings['connected'] = True
        
        
        #fstage = self.app.hardware['mcl_xyz_stage']
        cstage = self.app.hardware['asi_stage']

        #fstage.settings['connected'] = True
        cstage.settings['connected'] = True
        
        
        
        tcam.settings['auto_exposure'] = False
        tcam.settings['exposure'] = 0.010
        
        
        self.images = dict()
        self.rects = dict()
        self.timestamps = dict()
        self.xys = dict()

        cstage.settings['speed_xy'] = 5.0
        
        cstage.settings['x_target'] = -5.0
        cstage.settings['y_target'] =  0.0
        t_start = time.time()
        while cstage.is_busy_xy():
            if time.time() - t_start > 10.0:
                print("stage took too long to move to start, fail")
                return

        
        
        cstage.settings['speed_xy'] = 1.0
        
        for j in range(4):
            if self.interrupt_measurement_called:
                break
            print("y_target", cstage.settings['y_target'])            
            #cstage.settings['y_target'] += (0.3*4/3)
            cstage.settings['y_target'] = j*0.300
            t_start = time.time()
            while cstage.is_busy_xy():
                #print("busy moving...")
                if time.time() - t_start > 1.0:
                    print("stage took too long to move, fail")
                    break
            time.sleep(0.5)

            # Start X-motion
            #step = [+2.0, -2.0][j %2 == 0]
            #cstage.settings['x_target'] += step
            
            # Raster
            x_start = -5.0
            cstage.settings['speed_xy'] = 5.0
            cstage.settings['x_target'] = x_start
            while cstage.is_busy_xy():
                if time.time() - t_start > 15.0:
                    print("stage took too long to move, fail")
                    break
            
            cstage.settings['speed_xy'] = 1.0            
            x_t = +5.0
            
            # Serpentine            
#            x_start = cstage.settings['x_position']
#            x_t = [10.0, 13.2][j %2 == 0]

            print("starting line", j," at ", x_start, "traveling to", x_t)

            cstage.settings['x_target'] = x_t
            t_start = time.time()
            speed_xy = cstage.settings['speed_xy']
            

            i = 0
            while cstage.is_busy_xy():
                ts, self.im = self.get_rgb_image_with_timestamp()
                self.im = np.array(self.im)  # make a copy
                self.im = np.flip(self.im.swapaxes(0,1),0)
                self.im_aspect = self.im.shape[1]/self.im.shape[0]
                ij = (i,j)
                self.images[ij] = self.im.copy()
                self.timestamps[ij] = ts

                #predicted x position:
                x = x_start + np.sign(x_t-x_start)*speed_xy*(ts-t_start)
                y = cstage.settings['y_position']
                x *= 1e3
                y *= 1e3
                self.xys[ij] = x,y
                print("x", x)
                self.rects[ij] = self.get_current_rect(x, y)
                
                i+=1
                time.sleep(0.2)

                #print(i, cstage.settings['x_target'], "dt=", time.time() - t_start)

            
    def update_display(self):
        
        if not hasattr(self, 'img_items'):
            self.img_items = dict()
        
        print("plotting images", len(self.images))
        for ij, img in self.images.items():
            i, j = ij
            if not ij in self.img_items.keys():
                img_item = self.img_items[ij] = pg.ImageItem()
                self.plot.addItem(img_item)
            else:
                img_item = self.img_items[ij]
            img_item.setImage(img)
            img_item.setRect(pg.QtCore.QRectF(*self.rects[ij]))
            #img_item.setRect(pg.QtCore.QRectF(*rect))
         
#        self.img_item.setImage(self.im.copy())
#        self.img_item.setRect(pg.QtCore.QRectF(0,1,1,1))
            
    def get_rgb_image_with_timestamp(self):
        cam = self.app.hardware['toupcam'].cam

        data = cam.get_image_data()
        raw = data.view(np.uint8).reshape(data.shape + (-1,))
        bgr = raw[..., :3]
        return (cam._data_timestamp, bgr[..., ::-1])
    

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
        
        
    def on_new_img_scale(self):
        for ij, img_item in self.img_items.items():
            x,y = self.xys[ij]
            self.rects[ij] = r = self.get_current_rect(x,y)
            img_item.setRect(pg.QtCore.QRectF(*r))

    def on_new_edge_fade(self):
        for ij, img_item in self.img_items.items():
            im_alpha = edge_fade_img(self.images[ij], 
                                     tukey_alpha=0.01*self.settings['edge_fade'])
            img_item.setImage(im_alpha)
        
            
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
        
        
        # Setup HDF5 File
        # TODO
        
        for j,y in enumerate(y_array):
            if self.interrupt_measurement_called:
                break

            # Create empty strip image
            img_strip = self.image_strips[j] = np.zeros((Nx_strip,Ny,Nchan), dtype=np.uint8)
            print("img_strip shape", img_strip.shape)
            
            self.strip_rects[j] =(  
                x0 - S['center_x']*Nx*um_per_px/100,
                y  - S['center_y']*Ny*um_per_px/100, 
                um_per_px*Nx_strip,
                um_per_px*Ny)

            print("strip rect:", self.strip_rects[j])
            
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



