exec(open('sim.py').read().split('bad=[e')[0])
bad=[e for e in E if e['typ']=='HUY_SPOT']
for d in (5,30,60,120):
    for h in (120,240,480,720):
        run('SHORT hủy spot',bad,-1,d,h,0.15)
