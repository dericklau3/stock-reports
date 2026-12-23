"""RKLB 交割后首次复核。金额和股数均为百万，输入来源见同日底稿。从仓库内运行。"""
from decimal import Decimal as D
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[4]/'us-equity-research/scripts'))
from current_prices import check_timing, enterprise, ranges, display

def nums(line):
    return list(map(D, line.split()))

def row(name, line):
    a,b,c,d = nums(line)
    print(name,line,'QoQ/YoY %',display((c/b-1)*100),display((c/d-1)*100))
    return a,b,c,d

print('Q1 Q2 Q3 去年Q3')
launch=row('Launch','63.663 44.586 53.074 40.921')
product=row('SS产品','127.488 181.347 197.487 104.042')
service=row('SS服务','9.197 8.133 17.273 10.117')
ss=row('SS','136.685 189.480 214.760 114.159')
rk=row('RKLB','200.348 234.066 267.834 155.080')
ir=row('IRDM','219.057 225.237 245.733 226.935')
iserv=row('服务','158.029 161.328 187.498 165.243')
subs=[row(k,v) for k,v in [
    ('语音数据','57.433 58.387 58.002 59.930'),('IoT','45.966 47.071 48.669 46.707'),
    ('宽带','12.222 11.674 11.822 12.970'),('托管及其他','14.783 16.571 41.432 18.726'),
    ('政府服务','27.625 27.625 27.573 26.910')]]
eq=row('设备','20.219 20.767 19.045 21.507')
eng=row('工程','40.809 43.142 39.190 40.185')
com=row('商业工程','1.344 1.689 0.317 1.852')
gov=row('政府工程','39.465 41.453 38.873 38.333')
for i in range(4):
    assert product[i]+service[i]==ss[i] and ss[i]+launch[i]==rk[i]
    assert sum(x[i] for x in subs)==iserv[i]
    assert com[i]+gov[i]==eng[i] and iserv[i]+eq[i]+eng[i]==ir[i]
for key,ocf,cap,sbc in [('RKLB','-50.332 -134.407 -127.254','27.065 53.112 84.185','28.116 47.677 66.001'),
                        ('IRDM','71.615 185.762 281.706','29.955 51.791 79.238','11.382 28.740 48.972')]:
    for j,(x,y,z) in enumerate(zip(*[nums('0 '+s) for s in (ocf,cap,sbc)])):
        if j: print(key,j,'OCF CapEx FCF SBC',x-u,y-v,x-u-y+v,z-w)
        u,v,w=x,y,z
def ttm(line):
    a,b,c=nums(line)
    return a+b-c
rev=ttm('601.799 702.248 422.147')+ttm('871.659 690.027 658.719')
rfcf=ttm('-165.521 -127.254 -100.990')-ttm('156.285 84.185 106.631')
ifcf=ttm('400.073 281.706 291.478')-ttm('100.280 79.238 66.791')
print('TTM sales, FCF R/I/sum',rev,rfcf,ifcf,rfcf+ifcf)
eps=sum(nums('-0.09 -0.07 -0.08 -0.12'))
spot=D('56.24')
print('EPS TTM, FY27 adjusted PE',eps,spot/D('0.07'))
target=D('106.158479')
shares=sum(nums('632.020915 7.451200 40.951250'))+target*D('0.4')
cash=sum(nums('4447.665 160.290 95.894 -1.289 -1.716 -14.374 97.853 -214.346 -1924.982'))-target*D('27.16')
ev=shares*spot-cash
print('stock issued, cash, dividend',target*D('.4'),target*27,target*D('.16'))
print('shares netCash marketCap EV EV/TTM FCFyield%',shares,cash,shares*spot,ev,ev/rev,(rfcf+ifcf)/(shares*spot)*100)
sales=[4*(a+b) for a,b in zip(rk[:3],ir[:3])]
base=sum(sales)/3
print('annualized, 3Q mean',sales,base)
multiples=[]
for date,p in zip([17,18,21,22],nums('56.75 59.93 61.12 56.24')):
    close=f'2026-12-{date}T16:00:00-05:00'
    for released in ('2026-11-09T21:15:53+00:00','2026-10-20T11:01:14+00:00','2026-12-17T14:24:26+00:00'):
        check_timing(released,close,'2026-12-23T10:19:00+08:00')
    if date<22:
        multiples.append((p*shares-cash)/base)
        print(date,p,multiples[-1])
cases={'悲观':[(0,0),(1,0)],'基础':[(1,1),(2,1)],'乐观':[(2,1),(2,2)]}
prices={}
for k,indices in cases.items():
    prices[k]=[]
    for i,j in indices:
        value=enterprise(sales[i],multiples[j],cash,0,shares)
        print(k,i+1,sales[i],display(multiples[j]),display(value*shares-cash),display(value*shares))
        prices[k].append(value)
for k,pairs in ranges(spot,prices).items():
    print(k,[(str(display(p)),str(display(g))) for p,g in pairs])
print('最近三季均值改用TTM，固定基础倍数',display(enterprise(rev,multiples[1],cash,0,shares)))
