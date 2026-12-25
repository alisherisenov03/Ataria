"""Сборка макета: python3 nyfam_film.py КАДРЫ OUT.mp4 [CLEAN=1 без надписей]"""
import sys,os,glob,subprocess,cv2,numpy as np
import nyfilm as N
from nyfam_sh import SH
sys.path.insert(0,'/home/user/Ataria/brand/3d/sm23_studio'); import montazh as m
t=0; A={}
for s,d in SH: A[s]=t; t+=round(d*12)/12
z=A['s9']; N.T=round(t,3); N.B=z/35; N.CL=.30; N.BIG=[A['s3'],A['s3']+.53,A['s3']+1.07,A['s4'],A['s5'],A['s6'],A['s7'],A['s7']+.8,A['s8'],z]
N.T0=dict(a=0,cs1=1.9,b=A['s3'],cs2=A['s5'],c=A['s6'],cs3=A['s7'],d=z-1.8,cs4=z+.55,e=A['s10'])
D,O=sys.argv[1:3]; N.sound(O[:-4]+'.wav'); F=sorted(glob.glob(D+'/f*.png')); K=O[:-4]+'_k'; os.makedirs(K,exist_ok=True); IV,GO=(246,240,230,255),(236,208,160,255); ez=N.ez; print(len(F),t*12)
for i,f in enumerate(F):
    im=cv2.resize(cv2.imread(f),(1080,1920),interpolation=cv2.INTER_CUBIC); u=i/12
    if u<A['s2']: a=ez((u-.5)/.4)*ez((A['s2']-.25-u)/.3); m.over(im,m.line('До Нового года',74,3,IV),540,150,a); m.over(im,m.line('10 секунд',74,3,GO),540,246,a)
    v=u-A['s10']
    if v>0: m.over(im,m.logo(500),540,170,ez((v-.6)/.7)); m.over(im,m.line('С Новым годом!',70,3,GO),540,300,ez((v-1.1)/.7))
    m.over(im,m.line('макет Blender',28,1,(210,210,210,255)),540,1860,.6); im=(im*(1-ez((u-(t-.5))/.45))).astype(np.uint8); cv2.imwrite(f'{K}/{i:04d}.jpg',im,[1,95])
subprocess.run(['ffmpeg','-y','-v','error','-framerate','12','-i',K+'/%04d.jpg','-i',O[:-4]+'.wav','-r','24','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-af','loudnorm=I=-15:TP=-2','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',O],check=True)
