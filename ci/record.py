import ctypes, subprocess, os, time, math, base64
user = ctypes.windll.user32
user.SetProcessDPIAware()
import win32gui as gui, win32api as api, win32con as con
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
import mss, imageio_ffmpeg
W,H=960,540
root=tk.Tk()
root.overrideredirect(True)
root.geometry('960x540+0+0')
bg=Image.new("RGB",(W,H))
for y in range(H):
    for x in range(W):
        f=math.exp(-((x-385)**2+(y-190)**2)/115000)
        g=math.exp(-((x-780)**2+(y-470)**2)/75000)
        bg.putpixel((x,y),(int(10+f*29+g*43),int(13+f*36+g*6),int(26+f*65+g*46)))
tkbg=ImageTk.PhotoImage(bg)
tk.Label(root,image=tkbg,borderwidth=0).pack()
root.update()
env=dict(os.environ,QT_SCALE_FACTOR="1")
proc=subprocess.Popen([os.path.expandvars(r'%LOCALAPPDATA%\Programs\AGQuota\AGQuota.exe'),'--demo'],env=env)
for _ in range(160):
    root.update()
    hwnd=gui.FindWindow(None,"AGQuota")
    if hwnd and gui.IsWindowVisible(hwnd):break
    time.sleep(.1)
assert hwnd and gui.IsWindowVisible(hwnd)
gui.SetWindowPos(hwnd,con.HWND_TOPMOST,348,64,0,0,con.SWP_NOSIZE|con.SWP_SHOWWINDOW)
time.sleep(.4)
print('screen',api.GetSystemMetrics(0),api.GetSystemMetrics(1),gui.GetWindowRect(hwnd),flush=True)
assert api.GetSystemMetrics(0)>=W and api.GetSystemMetrics(1)>=H
# Real pointer input with deliberate reading pauses.
path=[(0,734,335),(1.4,690,306),(2.8,476,97),(4.5,476,97),(5.6,584,96),(7.4,584,96),
(8.2,500,85),(8.9,500,85),(10,573,216),(12.1,573,216),(13,565,332),(14.8,565,332),
(15.9,547,140),(16.5,547,140),(17.5,609,239),(19,609,239),(20,611,354),(22,611,354),
(23.5,602,98),(25.5,602,98),(26.6,444,94),(27,444,94),(28.6,590,71),(29.4,590,71),
(31,444,94),(31.5,444,94),(32.6,627,97),(33.5,627,97),(35,707,237),(40,728,282)]
events=[(8.5,2),(8.63,4),(16.1,2),(16.24,4),(24,2),(24.14,4),(26.9,2),(29,4),(29.3,2),(31.2,4),(33,2),(33.15,4)]
def position(t):
    for (a,x,y),(b,u,v) in zip(path,path[1:]):
        if t<=b:
            r=(t-a)/(b-a);r=r*r*(3-2*r)
            return round(x+(u-x)*r),round(y+(v-y)*r)
    return path[-1][1:]
fps=30
enc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r',str(fps),'-i','-','-c:v','libx264','-preset','veryfast','-crf','13','-pix_fmt','yuv420p','cloud.mp4'],stdin=subprocess.PIPE)
sct=mss.mss()
start=time.perf_counter()
last=-1
for i in range(39*fps):
    t=i/fps
    time.sleep(max(0,start+t-time.perf_counter()))
    root.update()
    api.SetCursorPos(position(t))
    while events and events[0][0]<=t:
        when,flag=events.pop(0)
        api.mouse_event(flag,0,0,0,0)
        if flag==2:last=t
    x,y=api.GetCursorPos()
    rect=gui.GetWindowRect(hwnd)
    if i in [30,300,540,858,1050]:
        print(t,rect,(x,y),flush=True)
        assert rect[2]-rect[0]==(360 if 9<t<33 else 264)
        if i==858: assert rect[0]>400
    shot=sct.grab(dict(left=0,top=0,width=W,height=H))
    frame=Image.frombytes('RGB',(W,H),shot.bgra,'raw','BGRX')
    if i==30:assert frame.getpixel((380,72))!=bg.getpixel((380,72))
    d=ImageDraw.Draw(frame)
    if t-last<.35:
        r=int(6+42*(t-last))
        d.ellipse((x-r,y-r,x+r,y+r),outline='#f8a8e5',width=2)
    d.polygon([(x+dx,y+dy) for dx,dy in [(0,0),(1,20),(6,15),(11,23),(15,21),(10,13),(18,13)]],fill='white',outline='#141129',width=1)
    enc.stdin.write(frame.tobytes())
enc.stdin.close()
assert enc.wait()==0
proc.terminate()
print('recorded seconds',time.perf_counter()-start)
data=base64.b64encode(open('cloud.mp4','rb').read()).decode()
for i in range(0,len(data),3000):print('VIDEO_FRAME:'+data[i:i+3000])
