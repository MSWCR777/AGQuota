import ctypes, subprocess, os, time, math, base64, sys
user=ctypes.windll.user32
user.SetProcessDPIAware()
import win32gui as gui, win32api as api, win32con as con
from PIL import Image, ImageDraw
import mss, imageio_ffmpeg, psutil, numpy as np
mode=api.EnumDisplaySettings(None,con.ENUM_CURRENT_SETTINGS)
for w,h in [(1600,900),(1366,768),(1280,720)]:
    mode.PelsWidth=w;mode.PelsHeight=h
    if api.ChangeDisplaySettings(mode,0)==0:break
time.sleep(1)
W,H=api.GetSystemMetrics(0),api.GetSystemMetrics(1)
print("SIZE",W,H,flush=True)
y,x=np.mgrid[0:H,0:W];x=x/W;y=y/H
a=np.exp(-((x-.76)**2+(y-.5)**2)*5)
b=np.exp(-((x-.1)**2+(y-.7)**2)*7)
rgb=np.stack([12+34*a+9*b,18+19*a+55*b,42+71*a+96*b],axis=2)
for i in range(5):
    z=y-(.64+.09*i+.19*np.cos(x*4+i*.39))
    rgb+=np.exp(-np.abs(z[:,:,None])*np.where(z[:,:,None]>0,13,135))*np.array([23+9*i,45,82-6*i])
Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save("wall.bmp")
user.SystemParametersInfoW(20,0,os.path.abspath('wall.bmp'),3)
gui.EnumWindows(lambda h,_: gui.ShowWindow(h,con.SW_MINIMIZE) if gui.IsWindowVisible(h) and gui.GetWindowText(h) and gui.GetClassName(h) not in ('Progman','Shell_TrayWnd','WorkerW') else None,None)
ag=subprocess.Popen([sys.argv[1],'--disable-gpu','--lang=zh-CN'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
sct=mss.mss()
def grab():
    shot=sct.grab(dict(left=0,top=0,width=W,height=H))
    return Image.frombytes('RGB',(W,H),shot.bgra,'raw','BGRX')
def windows():
    wins=[]
    def visit(h,_):
        if gui.IsWindowVisible(h) and gui.GetWindowText(h):
            pid=gui.GetWindowThreadProcessId(h)[1] if hasattr(gui,'GetWindowThreadProcessId') else userpid(h)
            try: name=psutil.Process(pid).name().lower()
            except psutil.Error:return
            if 'antigravity' in name:wins.append((h,name,gui.GetWindowRect(h)))
    gui.EnumWindows(visit,None)
    return wins
def userpid(h):
    pid=ctypes.c_ulong()
    user.GetWindowThreadProcessId(h,ctypes.byref(pid))
    return pid.value
for _ in range(90):
    time.sleep(.4)
    if windows():break
time.sleep(5)
print("CLIENT",windows(),flush=True)
assert windows()
client=max(windows(),key=lambda v:v[2][2]-v[2][0])[0]
gui.ShowWindow(client,con.SW_RESTORE)
gui.SetWindowPos(client,con.HWND_TOP,round(W*.065),round(H*.105),round(W*.87),round(H*.79),con.SWP_SHOWWINDOW)
time.sleep(1)
left,top,right,bottom=gui.GetWindowRect(client)
print("RECT",left,top,right,bottom,flush=True)
gui.ShowWindow(client,con.SW_MINIMIZE)
proc=subprocess.Popen([sys.executable,'ci/widget.py'],env=dict(os.environ,QT_SCALE_FACTOR="1"))
time.sleep(3)
def warmup():
    gui.ShowWindow(client,con.SW_RESTORE)
    time.sleep(3)
    for x,y in [(C,26),(C+78,84),(C-72,84),(C+149,41)]:
        api.SetCursorPos((x,y))
        api.mouse_event(2,0,0,0,0)
        time.sleep(.1)
        api.mouse_event(4,0,0,0,0)
        time.sleep(5 if y==26 else 1)
    gui.ShowWindow(client,con.SW_MINIMIZE)
    time.sleep(2)
C=W//2
warmup()
def clean(h,_):
    if gui.GetWindowText(h)=="System Properties":
        gui.ShowWindow(h,con.SW_HIDE)
gui.EnumWindows(clean,None)
def visible():
    h=gui.FindWindow(None,"AGQuota")
    return bool(h and gui.IsWindowVisible(h))
print("INITIAL",visible(),flush=True)
C=W//2; dx=int(W*.255); dy=round(H*.22)
path=[(0,C+187,H*.65),(1.6,C+222,H-23),(2,C+222,H-23),(4,C+180,110),(5.5,C-52,42),(7,C+79,42),(8,C+35,28),(8.7,C+35,28),
(10,C+89,155),(12,C+101,275),(14,C+74,84),(14.6,C+74,84),(16,C+100,164),(18,C+116,43),(19,C+116,43),
(20,C-23,38),(20.4,C-23,38),(22,C-23+dx,38+dy),(23,C-23+dx,38+dy),(24,C+149+dx,41+dy),(24.6,C+149+dx,41+dy),
(26,C+dx,30+dy),(26.4,C+dx,30+dy),(28,C+dx,31),(29,C+dx,31),
(30,right-118,top+17),(31,right-118,top+17),(33.5,C+222,H-22),(34,C+222,H-22),(36,C+dx,30),(37,C+dx,30),(38.7,C,30),(39.3,C,30),(41,C+65,30),(42,C+65,30),(43,C+150,40),(44,C+150,40),(45,C+260,186),(49,C+300,220)]
events=[]
for a,b in [(8.3,8.45),(14.2,14.35),(18.5,18.65),(20.3,22.4),(24.3,24.45),(26.2,28.3),(36.8,39),(41.4,41.55),(43.6,43.75)]:
    events.extend([(a,2),(b,4)])
def position(t):
    for (a,x,y),(b,u,v) in zip(path,path[1:]):
        if t<=b:
            r=(t-a)/(b-a);r=r*r*(3-2*r)
            return round(x+(u-x)*r),round(y+(v-y)*r)
    return path[-1][1:]
fps=30
enc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','cloud.mp4'],stdin=subprocess.PIPE)
sct=mss.mss()
start=time.perf_counter()
last=-1
for i in range(48*fps):
    t=i/fps
    time.sleep(max(0,start+t-time.perf_counter()))
    if i in (54,1014):
        gui.ShowWindow(client,con.SW_RESTORE)
        gui.SetWindowPos(client,con.HWND_TOP,0,0,0,0,con.SWP_NOMOVE|con.SWP_NOSIZE|con.SWP_SHOWWINDOW)
        last=t
    if i==915:
        gui.ShowWindow(client,con.SW_MINIMIZE)
        last=t
    if i in (30,150,300,675,750,876,972,1080,1260,1380):
        h=gui.FindWindow(None,"AGQuota")
        print("STATE",t,visible(),gui.GetWindowRect(h) if h else None,flush=True)
    api.SetCursorPos(position(t))
    while events and events[0][0]<=t:
        when,flag=events.pop(0)
        api.mouse_event(flag,0,0,0,0)
        if flag==2:last=t
    x,y=api.GetCursorPos()
    frame=grab()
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
