# plates.sh id... : renders the set for each photo from conf.json
cd /tmp/claude-0/s/104110141697/scratchpad/n
for n in "$@"; do eval $(python3 -c "
import json;c=json.load(open('conf.json'))['$n'];print('A=\"%s %s %s %s 0 %s\"'%(c['el'],c['fw'],c['u'],c['v'],str(c.get('R',.62))+' '+str(c.get('pw',960))+' '+str(c.get('asp',1.25))))"); SPP=${SPP:-20} ../bl/bin/python plate.py $PWD/p/$n.png $A >p/$n.log 2>&1; echo $n; done
