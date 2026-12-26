"""Плитка «наволочка» на главных фото «Комфорта» и «Бабочки»: блестящая розовая ткань с эталона. 0 кредитов."""
import cv2, os
D=os.path.dirname(os.path.abspath(__file__))+'/../'
cv2.imwrite(D+'silk/gen/fix/etalon_tile.jpg',cv2.imread(D+'../../ETALON/silk_butterfly_ETALON.png')[810:1792,540:1440],[1,95])
