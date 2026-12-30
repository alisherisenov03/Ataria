import fitz
d=fitz.open('in/d.pdf');p=d[0]
print(p.rect, d.get_ocgs())
mm=25.4/72
from collections import Counter
xs=Counter();ys=Counter()
for g in p.get_drawings():
  r=g['rect']
  print(g['type'],g.get('color'),g.get('width'),g.get('dashes'),[round(v*mm,1) for v in r],len(g['items']), g.get('layer'))
