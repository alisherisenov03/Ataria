"""Концовка из стокового видео с настоящими людьми. Подключается из takt11 (NR=7): кадр 4К -> вертикальный кроп, часы на стеллаже, отъезд, панорама за мальчиком."""
import cv2,numpy as np
K=1920/2160; U=1080/1280*0+1920/720   # U: из единиц 1280x720 в пиксели выхода
class Stok:
    def __init__(s,path,TR): s.c=cv2.VideoCapture(path); s.k=-1; s.f=None; s.n=int(s.c.get(7)); s.TR=TR
    def get(s,k):
        k=min(max(0,k),s.n-1)
        if k<s.k: s.c.set(1,k); s.k=k-1
        while s.k<k:
            ok,f=s.c.read()
            if not ok: break
            s.f=f; s.k+=1
        return s.f
    def dx(s,k,ez):   # левый край кропа в единицах 1280
        return 262+(706-262)*ez((k-104)/62.)
