from pathlib import Path
import requests, json, re, html, math, time
from PIL import Image, ImageDraw, ImageFont, ImageOps
from io import BytesIO
import sys
sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'images'
OUT.mkdir(exist_ok=True)
S = requests.Session()
S.headers['User-Agent'] = 'ItalyPersonalTravelGuide/1.0 (personal research, attributed Commons photographs)'
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
S.mount('https://', HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1.5, status_forcelist=[429,500,502,503,504])))
API = 'https://commons.wikimedia.org/w/api.php'

def clean(s):
    return html.unescape(re.sub('<[^>]+>', '', s or '')).strip()

def info(title):
    j = S.get(API, params={'action':'query','format':'json','titles':title,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1440}, timeout=35).json()
    return next(iter(j['query']['pages'].values()))

def find(q):
    j = S.get(API, params={'action':'query','format':'json','list':'search','srsearch':q,'srnamespace':6,'srlimit':3}, timeout=35).json()
    return [x['title'] for x in j['query']['search']]

def photos():
    specs = [
        ('06-venice-carnival.jpg','威尼斯狂欢节：圣马可广场的面具服饰','File:Couple of masks in Venice.jpg',None),
        ('07-florence-duomo.jpg','佛罗伦萨：从米开朗琪罗广场眺望城市','File:Panorama of Florence from Piazzale Michelangelo.jpg',None),
        ('08-rome-colosseum.jpg','罗马：斗兽场','File:Colosseum of Rome, Italy.jpg',None),
        ('09-venice-san-marco.jpg','威尼斯：圣马可大教堂',None,'Basilica San Marco Venice facade filetype:bitmap'),
        ('10-florence-ponte-vecchio.jpg','佛罗伦萨：老桥',None,'Ponte Vecchio Florence river filetype:bitmap'),
        ('11-rome-pantheon.jpg','罗马：万神殿','File:Pantheon (Rome) front.jpg',None),
        ('12-vatican-st-peter.jpg','梵蒂冈：圣彼得广场俯瞰',None,'Saint Peter Square Vatican Basilica panorama filetype:bitmap'),
        ('13-marcus-aurelius.jpg','罗马：《沉思录》作者马可·奥勒留骑马像',None,'Equestrian statue Marcus Aurelius Capitoline Museum filetype:bitmap'),
    ]
    mf=ROOT/'sources'/'photo_manifest.json'
    manifest = json.loads(mf.read_text(encoding='utf-8')) if mf.exists() else []
    for fname, caption, title, query in specs:
        if any(m['file']==fname and (title is None or m['title']==title) for m in manifest) and (OUT/fname).exists():
            continue
        manifest=[m for m in manifest if m['file']!=fname]
        try:
            candidates = [title] if title else find(query)
            for candidate in candidates:
                p = info(candidate)
                if 'imageinfo' not in p:
                    continue
                ii = p['imageinfo'][0]
                em = ii.get('extmetadata',{})
                license_name = clean(em.get('LicenseShortName',{}).get('value',''))
                if not any(v in license_name.lower() for v in ['cc','public domain','pdm']):
                    continue
                r = S.get(ii.get('thumburl') or ii['url'], timeout=45)
                r.raise_for_status()
                im = Image.open(BytesIO(r.content)).convert('RGB')
                im.thumbnail((1600,1200))
                im.save(OUT/fname, quality=89, optimize=True)
                manifest.append({'file':fname,'caption':caption,'title':p['title'],'source':ii['descriptionurl'],'author':clean(em.get('Artist',{}).get('value','')),'license':license_name,'license_url':em.get('LicenseUrl',{}).get('value',''),'download_url':ii.get('thumburl') or ii['url'],'date':clean(em.get('DateTimeOriginal',{}).get('value','')),'transform':'仅缩小尺寸并转换为 JPEG；照片内容未改动'})
                print(fname, p['title'], license_name, flush=True)
                break
            else:
                print('NO IMAGE', fname, candidates, flush=True)
        except Exception as e:
            print('PHOTO ERROR',fname,type(e).__name__,str(e)[:180],flush=True)
    (ROOT/'sources'/'photo_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    thumbs = Image.new('RGB',(1200,math.ceil(len(manifest)/3)*300),'#f4f2eb')
    d=ImageDraw.Draw(thumbs)
    for i,m in enumerate(manifest):
        im=Image.open(OUT/m['file']); im.thumbnail((390,250))
        x=(i%3)*400;y=(i//3)*300
        thumbs.paste(im,(x+(400-im.width)//2,y))
        d.text((x+8,y+254),m['file'],font=font(18),fill='#172c36')
    thumbs.save(ROOT/'sources'/'photo-contact-sheet.jpg',quality=85)

def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc',size)

BG='#f7f5ee'; INK='#173b43'; TEAL='#167d8d'; ORANGE='#c26838'; PURPLE='#665086'; WATER='#dceef1'

def text(d,xy,s,size=24,color=INK,bold=False):
    d.text(xy,s,font=font(size,bold),fill=color)

def arrow(d,a,b,color,width=5):
    d.line([a,b],fill=color,width=width)
    dx=b[0]-a[0];dy=b[1]-a[1]; n=math.hypot(dx,dy)
    if n<35:return
    ux,uy=dx/n,dy/n; bx,by=b[0]-ux*22,b[1]-uy*22
    d.polygon([b,(bx-uy*9,by+ux*9),(bx+uy*9,by-ux*9)],fill=color)

def base(title,sub):
    im=Image.new('RGB',(1800,1200),BG);d=ImageDraw.Draw(im)
    text(d,(70,45),title,42,bold=True)
    text(d,(72,112),sub,24,color='#49636a')
    d.line((70,168,1730,168),fill='#c7d0c9',width=2)
    return im,d

def city(filename,title,subtitle,bounds,pts,routes,river=None,notes=()):
    im,d=base(title,subtitle)
    x0,y0,w,h=80,215,1020,800
    lon0,lon1,lat0,lat1=bounds
    def xy(lon,lat):
        sx=w/((lon1-lon0)*math.cos(math.radians((lat0+lat1)/2)))
        sy=h/(lat1-lat0)
        scale=min(sx,sy)
        aw=(lon1-lon0)*math.cos(math.radians((lat0+lat1)/2))*scale
        ah=(lat1-lat0)*scale
        return (x0+(w-aw)/2+(lon-lon0)*math.cos(math.radians((lat0+lat1)/2))*scale,y0+(h-ah)/2+(lat1-lat)*scale)
    d.rectangle((65,195,1115,1035),fill='#fffdf8',outline='#deded0',width=2)
    if river:
        rv=[xy(*p) for p in river]
        d.line(rv,fill=WATER,width=38,joint='curve')
    coords={k:xy(v[0],v[1]) for k,v in pts.items()}
    for color,ids,label in routes:
        for a,b in zip(ids,ids[1:]):
            ax,ay=coords[a];bx,by=coords[b];dist=math.hypot(bx-ax,by-ay)
            if dist:
                ux,uy=(bx-ax)/dist,(by-ay)/dist
                # Dashed sequence connectors: not turn-by-turn paths.
                steps=int(max(1,dist//22))
                for j in range(steps):
                    st=j/steps;en=min(1,(j+.6)/steps)
                    d.line((ax+(bx-ax)*st,ay+(by-ay)*st,ax+(bx-ax)*en,ay+(by-ay)*en),fill=color,width=4)
                p=(bx-ux*25,by-uy*25);q=(bx-ux*42,by-uy*42)
                arrow(d,q,p,color,4)
    for k,(lon,lat,label) in pts.items():
        x,y=coords[k];d.ellipse((x-22,y-22,x+22,y+22),fill=TEAL,outline=BG,width=3)
        f=font(21,True);tw,th=d.textsize(k,font=f)
        d.text((x-tw/2,y-16),k,font=f,fill='white')
    text(d,(1020,218),'北 ↑',23,bold=True)
    yy=210
    for color,ids,label in routes:
        d.rectangle((1160,yy+4,1190,yy+30),fill=color)
        text(d,(1205,yy),label,25,bold=True,color=color);yy+=45
        text(d,(1160,yy),' → '.join(ids),23,color=color);yy+=58
    for k,(_,_,label) in pts.items():
        text(d,(1160,yy),f'{k}  {label}',24);yy+=43
    yy=max(yy+28,900)
    for n in notes:
        text(d,(1160,yy),n,21,color='#49636a');yy+=37
    text(d,(75,1085),'点位按经纬度投影；虚线仅表示游览顺序，不表示街道、桥梁或可直接穿行的路线。',23,color='#49636a')
    text(d,(75,1127),'实际步行与乘车请点正文 Google Maps 链接；过河、过水道须走桥或使用指定交通。',23,color='#49636a')
    im.save(OUT/filename,optimize=True)

def overview():
    im,d=base('意大利双人行｜从面具到文艺复兴，再到古罗马','2027.02.03–02.10  ·  威尼斯 2 晚 + 佛罗伦萨 2 晚 + 罗马 2 晚  ·  国内落地日已计入')
    # Public-domain Natural Earth country outlines; itinerary lines are schematic.
    url='https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson'
    r=S.get(url,timeout=35);r.raise_for_status();geo=r.json()
    def xy(lon,lat):return (95+(lon-6.5)*76,980-(lat-36.5)*76)
    layer=Image.new('RGB',im.size,WATER);ld=ImageDraw.Draw(layer)
    for feat in geo['features']:
        g=feat['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        for poly in polys:
            ring=poly[0]
            if not any(6<=p[0]<=19 and 36<=p[1]<=48 for p in ring):continue
            coords=[xy(*p) for p in ring]
            fill='#fffaf0' if feat['properties'].get('ADMIN')=='Italy' else '#e9e9df'
            ld.polygon(coords,fill=fill,outline='#bdc5bb')
    im.paste(layer.crop((65,195,1035,1050)),(65,195))
    towns=[('威尼斯',12.3155,45.4408,'2/3–2/5'),('佛罗伦萨',11.2558,43.7696,'2/5–2/7'),('罗马',12.4964,41.9028,'2/7–2/9')]
    for a,b in zip(towns,towns[1:]):arrow(d,xy(a[1],a[2]),xy(b[1],b[2]),ORANGE,7)
    for label,lon,lat,dates in towns:
        x,y=xy(lon,lat);d.ellipse((x-13,y-13,x+13,y+13),fill=TEAL,outline='white',width=3)
        text(d,(x+23,y-24),label,29,bold=True);text(d,(x+23,y+18),dates,22)
    blocks=[('01  威尼斯｜狂欢节','2/3 抵达、里亚托桥与面具街景','2/4 圣马可广场、大教堂、水城漫步'),('02  佛罗伦萨｜带走三本书','2/5 百花教堂、Giunti Odeon 购书','2/6 乌菲齐、圣十字教堂、老桥日落'),('03  罗马｜《沉思录》的城市','2/7 历史中心、书店补购','2/8 梵蒂冈；2/9 斗兽场后晚班机')]
    y=245
    for title,a,b in blocks:
        text(d,(1100,y),title,30,bold=True);text(d,(1100,y+64),a,24);text(d,(1100,y+105),b,24);y+=230
    text(d,(1100,970),'威尼斯 → 佛罗伦萨：高铁约 2小时15分',24,color=ORANGE)
    text(d,(1100,1010),'佛罗伦萨 → 罗马：高铁约 1小时35分',24,color=ORANGE)
    text(d,(75,1090),'路线示意，并非航班或火车出票记录。2/9 须选罗马 19:00 后起飞、2/10 抵华的航班。',23,color='#49636a')
    text(d,(75,1130),'国界底图：Natural Earth（公共领域）；点位与连线为行程示意，非实际铁路轨迹。',22,color='#49636a')
    im.save(OUT/'01-route-overview.png',optimize=True)

def maps():
    overview()
    city('02-venice-route.png','威尼斯｜面具、运河与圣马可广场','2/3 抵达后慢走；2/4 完整狂欢节日。住宿优先 Cannaregio / 里亚托一带。',
         (12.315,12.347,45.429,45.448),{
             'A':(12.3210,45.4407,'Santa Lucia 火车站'),
             'B':(12.3360,45.4379,'里亚托桥'),
             'C':(12.3421,45.4386,'Acqua Alta 书店'),
             'D':(12.3385,45.4340,'圣马可广场 / 大教堂'),
             'E':(12.3404,45.4337,'总督宫 / 叹息桥'),
             'F':(12.3283,45.4316,'学院桥')},
         [(TEAL,['A','B'],'2/3：抵达、运河夜景'),(ORANGE,['B','D','E','C','F'],'2/4：主游览线')],
         river=[(12.320,45.441),(12.326,45.442),(12.331,45.441),(12.335,45.438),(12.332,45.435),(12.329,45.434),(12.327,45.432),(12.331,45.430),(12.337,45.430),(12.341,45.432)],
         notes=['可坐 1 号水巴看大运河','狂欢节节目须另查官网'])
    city('03-florence-route.png','佛罗伦萨｜艺术与三本书的步行圈','2/5 教堂与主购书；2/6 乌菲齐、作家纪念地、老桥。米开朗琪罗广场为体力允许时加选。',
         (11.244,11.272,43.763,43.780),{
             'A':(11.2486,43.7763,'SMN 火车站'),
             'B':(11.2495,43.7746,'新圣母教堂'),
             'C':(11.2532,43.7736,'Feltrinelli Cerretani'),
             'D':(11.2565,43.7731,'圣母百花大教堂'),
             'E':(11.2522,43.7707,'Giunti Odeon 书店'),
             'F':(11.2556,43.7696,'领主广场 / 旧宫'),
             'G':(11.2559,43.7687,'乌菲齐美术馆'),
             'H':(11.2625,43.7687,'圣十字教堂'),
             'I':(11.2531,43.7680,'老桥')},
         [(TEAL,['A','B','C','D','E'],'2/5：到达、教堂、买书'),(ORANGE,['G','F','H','I'],'2/6：艺术与作家')],
         river=[(11.243,43.7690),(11.249,43.7685),(11.253,43.7680),(11.258,43.7665),(11.265,43.7659),(11.273,43.7655)],
         notes=['三本书优先在 E 买齐','C 为购书与补货后备'])
    city('04-rome-centre-route.png','罗马历史中心｜第一天下午先把《沉思录》买好','2/7 从 Firenze SMN 到 Roma Termini，酒店寄存行李后开始；当天不安排斗兽场入内。',
         (12.468,12.490,41.892,41.908),{
             'A':(12.4731,41.8992,'纳沃纳广场'),
             'B':(12.4769,41.8986,'万神殿'),
             'C':(12.4768,41.8950,'Feltrinelli Argentina'),
             'D':(12.4833,41.9009,'许愿池'),
             'E':(12.4823,41.9059,'西班牙广场')},
         [(TEAL,['A','B','C','D','E'],'2/7：历史中心与书店')],
         notes=['万神殿首个周日规则另查','书店营业时间出发前复核','全日步行约 5–7 公里'])
    city('05-rome-vatican-ancient-route.png','罗马｜梵蒂冈与古罗马分两天参观','2/8 梵蒂冈博物馆 → 圣彼得大教堂；2/9 斗兽场 → 古罗马广场 → 取行李 → FCO 机场。',
         (12.445,12.504,41.886,41.911),{
             'A':(12.4533,41.9065,'梵蒂冈博物馆入口'),
             'B':(12.4539,41.9022,'圣彼得大教堂'),
             'C':(12.4663,41.9031,'圣天使堡（外观）'),
             'D':(12.4825,41.8929,'卡比托利欧广场 / 博物馆'),
             'E':(12.4922,41.8902,'斗兽场'),
             'F':(12.4853,41.8925,'古罗马广场')},
         [(TEAL,['A','B','C'],'2/8：梵蒂冈'),(ORANGE,['E','F'],'2/9：古罗马'),(PURPLE,['D'],'D 为加选，优先保证体力')],
         river=[(12.465,41.911),(12.469,41.907),(12.470,41.904),(12.466,41.901),(12.467,41.897),(12.471,41.895),(12.475,41.892),(12.480,41.889)],
         notes=['A 与 B 入口不在同一侧','2/9 午后只留机场交通','冬季遗址 16:30 关闭'])

if __name__=='__main__':
    import sys
    if len(sys.argv)<2 or sys.argv[1]=='all':
        photos();maps()
    elif sys.argv[1]=='photos':photos()
    elif sys.argv[1]=='maps':maps()
