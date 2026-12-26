"""Ручная ретушь сцен (0 кредитов): бирка с эталона, лишний кант снизу, чужая марка на машинке."""
import cv2, numpy as np, os
D=os.path.dirname(os.path.abspath(__file__)); G=D+'/../gen/'
ET=cv2.imread(D+'/../../../pillow2_wave/gen/wave_ETALON_bed_2k.png')
TQ=np.float32([[753,1593],[855,1635],[823,1669],[718,1624]])
def tag(im,q,gain=1.0):
    M=cv2.getPerspectiveTransform(TQ,np.float32(q)); h,w=im.shape[:2]
    t=cv2.warpPerspective(ET,M,(w,h),flags=cv2.INTER_AREA).astype(np.float32)*gain
    m=np.zeros((h,w),np.uint8); cv2.fillConvexPoly(m,np.int32(q),255)
    a=(cv2.GaussianBlur(m,(0,0),1.0)/255.)[...,None]
    return np.clip(im*(1-a)+t*a,0,255).astype(np.uint8)
def clone(im,poly,dx,dy,f=5):
    m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[np.int32(poly)],255)
    a=(cv2.GaussianBlur(m,(0,0),f)/255.)[...,None]
    s=cv2.warpAffine(im,np.float32([[1,0,-dx],[0,1,-dy]]),(im.shape[1],im.shape[0]))
    return (im*(1-a)+s*a).astype(np.uint8)
im=cv2.imread(G+'09.png')
im=clone(im,[(1050,2050),(1125,2085),(1015,2205),(945,2165)],150,-128)
im=tag(im,[(684,2126),(764,2168),(739,2192),(656,2149)],.95); cv2.imwrite(G+'fix/09.jpg',im)
im=cv2.imread(G+'06.png'); H,W=im.shape[:2]
im=clone(im,[(182,1398),(400,1441),(640,1492),(775,1519),(779,1548),(640,1521),(400,1470),(186,1427)],0,-32,2)
im=tag(im,[(636,1507),(716,1530),(690,1562),(610,1541)],1.05); cv2.imwrite(G+'fix/06.jpg',im)
im=cv2.imread(G+'11.png'); x0,x1,y0,y1=280,395,825,880
p=im[y0:y1,x0:x1]; mk=np.zeros(im.shape[:2],np.uint8); mk[y0:y1,x0:x1]=255
im=cv2.inpaint(im,mk,5,cv2.INPAINT_TELEA); cv2.imwrite(G+'fix/11.jpg',im)
im=cv2.imread(G+'12.png')
im=tag(im,[(957,2132),(1013,2053),(1041,2074),(981,2151)],1.0); cv2.imwrite(G+'fix/12.jpg',im)
