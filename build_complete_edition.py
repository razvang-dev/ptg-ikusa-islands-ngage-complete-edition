#!/usr/bin/env python3
"""
Pathway to Glory: Ikusa Islands - v1.05 Complete Edition (Nokia N-Gage)
Build script by RazvanG - https://github.com/razvang-dev

Combines YOUR OWN dumps of the retail game (v1.05) and the E3 2005 demo
into one game with the demo mission as an extra main menu option.
This script contains no files from either game: without both dumps it
cannot build anything.

Needs Python 3.8 or newer. Nothing else to install.

  Easy way:   put this script and both dumps (.zip or folder) in one
              folder and run   python build_complete_edition.py
  Or:         python build_complete_edition.py RETAIL_DUMP E3_DUMP [-o OUTPUT.zip]

The dumps can be given in any order. They are only read, never changed.
"""
import argparse,hashlib,os,re,struct,sys,time,zipfile,zlib

GAME='Pathway to Glory Ikusa Islands (v1.05 Complete Edition)'
OUTPUT='Pathway_to_Glory_Ikusa_Islands_v1.05_Complete_Edition.zip'
APP,PAK='system/apps/6r82/6r82.app','system/apps/6r82/data.pak'
SHA256={
    'retail':{APP:'0dd190981ef9030097c1bf345ca4c56dead3a7a23bcd6c6e9b1650c83fb9041b',
              PAK:'4f2a935b7431918afc2629d589c60a96ae4c685ea9a455f966a7696eb2d5051e'},
    'E3 demo':{APP:'0dcd1709440a0e4a4b69deca8473e20a13f424db6bc8b607d407da216e627ed5',
               PAK:'843550f51fe49c1cf71a76919b79a22955690b3dbc5369d662e6a070b8e16830'},
}

# ----------------------------------------------------------------------
# Reading the dumps
# ----------------------------------------------------------------------
class Dump:
    """A game dump, either a folder or a .zip. Files are found by lower-case path below the card root."""
    def __init__(s,path):
        s.path=path;s.files={};names=[]
        s.zip=None
        if os.path.isdir(path):
            for r,_,f in os.walk(path):
                names+=[os.path.relpath(os.path.join(r,x),path).replace(os.sep,'/') for x in f]
        else:
            s.zip=zipfile.ZipFile(path);names=[i.filename for i in s.zip.infolist() if not i.is_dir()]
        roots=sorted({n[:-len(APP)] for n in names if n.lower().endswith(APP) and (len(n)==len(APP) or n[-len(APP)-1]=='/')},key=len)
        s.root=roots[0] if roots else None
        if s.root is None:return
        for n in names:
            rel=n[len(s.root):]
            if n.startswith(s.root) and '..' not in rel.split('/'):s.files[rel.lower()]=(rel,n)
    def read(s,rel):
        n=s.files[rel][1]
        if s.zip:return s.zip.read(n)
        with open(os.path.join(s.path,n),'rb') as f:return f.read()
    def kind(s):
        if s.root is None or PAK not in s.files:return None
        for k,v in SHA256.items():
            if all(hashlib.sha256(s.read(p)).hexdigest()==h for p,h in v.items()):return k
        return 'unknown'
    def mmc_id(s):
        m=re.search(r'MMC-ID[ _]+([0-9A-Fa-f]+(?:-[0-9A-Fa-f]+){3})',os.path.abspath(s.path)+'/'+s.root)
        return m.group(1) if m else None

def pick_dumps(paths):
    found={};bad=[]
    if not paths:
        here=os.path.dirname(os.path.abspath(__file__))
        paths=[os.path.join(here,x) for x in sorted(os.listdir(here)) if x!=OUTPUT and (x.lower().endswith('.zip') or os.path.isdir(os.path.join(here,x)))]
    for p in paths:
        if not os.path.exists(p):sys.exit('Not found: '+p)
        try:d=Dump(p);k=d.kind()
        except zipfile.BadZipFile:k=None
        if k in SHA256:found.setdefault(k,d);print(f'  {k:8} {os.path.basename(os.path.abspath(p))}')
        elif k:bad.append(p)
    miss=[k for k in SHA256 if k not in found]
    if miss:
        msg='\nMissing: '+' and '.join({'retail':'the retail v1.05 dump','E3 demo':'the E3 2005 demo dump (v05115, RC11)'}[k] for k in miss)
        if bad:msg+='\nThese look like the game, but are another version or a modified copy:\n  '+'\n  '.join(bad)
        sys.exit(msg)
    return found['retail'],found['E3 demo']

# ----------------------------------------------------------------------
# data.pak: a table of 17-byte records (name hash, packed size, size,
# compressed flag, offset) followed by zlib-compressed files
# ----------------------------------------------------------------------
def load(d):
    a,n=struct.unpack_from('<II',d,0);r={};order=[]
    for i in range(n):
        h,c,u,f,o=struct.unpack_from('<IIIBI',d,8+17*i);r[h]=(c,u,f,o);order.append(h)
    return d,r,order
def get(d,e):
    c,u,f,o=e;b=d[o:o+c]
    return zlib.decompressobj().decompress(b) if f else b
def nh(s):
    """The game's file name hash."""
    a=0;b=len(s)
    for c in s.upper().replace('\\','/').encode('latin1'):
        a=(a+b*c)&0xffffffff
        sb=b-(1<<32) if b>>31 else b
        b=((sb>>16)+18000*(b&0xffff))&0xffffffff
    return a&0x7fffffff

# ----------------------------------------------------------------------
# 6r82.app: (address, retail instruction, new instruction)
# ----------------------------------------------------------------------
BASE,HEAD=0x10000000,0x7c
PATCHES=[
    (0x10020db8, 0xe5c43058, 0xe5843058),  # button: clear the artwork flag
    (0x10021350, 0xe59f107c, 0xeb064c2d),  # button artwork: retail or E3
    (0x10073a44, 0xe5c5401c, 0xe585401c),  # session object: clear the E3 marker
    (0x10073ab4, 0xe92d41f0, 0xea0501cc),  # session ends: back to retail wording
    (0x10075534, 0xe59f12c8, 0xeb04fb1e),  # new solo game: choose the first level
    (0x10075ce8, 0xe3550001, 0xeb04f977),  # E3 mission does not write the autosave
    (0x10075da8, 0xe20440ff, 0xeb04f94c),  # mark an E3 campaign as finished
    (0x100c2614, 0xe59d0004, 0xeb03c6fa),  # main menu: back to retail wording
    (0x100c26b0, 0xe3500003, 0xea03c69a),  # main menu: handle the fifth button
    (0x100c2728, 0xe3a03002, 0xe3a03003),  # main menu: Options is now item 3
    (0x100c27cc, 0xe3a03003, 0xe3a03004),  # main menu: N-Gage Arena is now item 4
    (0x10110f94, 0xe5953014, 0xeb028cd7),  # E3 completion text
    (0x10111028, 0xe59f1004, 0xeb028cb9),  # E3 completion menu
    (0x1011a2fc, 0xe5864024, 0xeb026809),  # menu highlight moved: switch the look
    (0x1013e0b0, 0xe59f117c, 0xeb01d86d),  # campaign: choose the campaign file
    (0x1013f7e8, 0x1b000039, 0x1b01d2b3),  # E3 mission does not unlock difficulties
    (0x101501f0, 0xe3a00028, 0xe3a0002c),  # text tables: room for the wording mode
    (0x1015bb5c, 0xebfbe89c, 0xeb0161ae),  # text tables: pick retail or E3 wording
]
# New ARM code placed after the retail code. Its source is at the end of this file.
CODE=bytes.fromhex('''
040050e30100000a030050e36039fcea040097e5003090e510c093e50fe0a0e11cff2fe1490ea0e3040080e2da71ffeb
000050e30f00000a2afefaeb0040a0e10130a0e31d30c4e50120a0e3150000eb003094e514c093e50fe0a0e11cff2fe1
0400a0e1003094e50310a0e344c093e50fe0a0e11cff2fe13d77faebdd6ffeebcd98feeb0230a0e3008086e5043086e5
8d39fcea1d10d7e5000051e39e1f8f12961f8f021eff2fe10f502de93077faeb0170feeb08209de5000052e3e320a013
282080e50f50bde81eff2fe10020a0e304e02de5f3ffffeb04e09de4f0412de92cfefaea04e02de50020a0e3edffffeb
04e09de404009de51eff2fe1002091e50130d2e4000053e3e986fa0a010053e3faffff1a283098e5e30053e30210a001
1286fa0a10402de9014042e20030a0e30030c4e5001091e50c86faeb0130a0e30030c4e51040bde81eff2fe120109de5
001091e50120d1e4000052e30600000a650052e30020d105330052030120d1055f005203f6ffff1a0120a0e30720c9e5
04e02de5c7ffffeb04e09de4000052e3721f8f12671f8f021eff2fe107c0d0e500005ce31eff2f11812dfeea010055e3
1eff2f1107c0d8e500005ce31eff2fe1ff4014e21eff2f0107c0d8e500005ce3024084131eff2fe11030d5e5020013e3
143095051eff2f010600a0e1651f8fe22f73fdea1010d5e5020011e3791f8f12811f8f021eff2fe1244086e5f0412de9
08d04de24d30a0e30020a0e300308de504208de50600a0e10d10a0e18197fdeb005050e22900000a0020a0e30230a0e3
00208de504308de50600a0e10d10a0e17897fdeb040050e10170a0030070a0132030d5e5070053e11c00000a2070c5e5
4e30a0e30020a0e300308de504208de50600a0e10d10a0e16a97fdeb000050e32070c0150030a0e300308de50180a0e3
04808de50600a0e10d10a0e16197fdeb004050e20600000a5c0044e25970c0e51c5094e50030a0e31c3084e5c7b3f9eb
1c5084e5018088e2050058e3efffffda08d08de2f041bde81eff2fe15910d6e5000051e3d0108f12b0108f021eff2fe1
6c6576656c732f7370315f70616e74656c6c657269612e74656500006c6576656c732f73705f65335f70616369666963
2e74656500000000646174612f6c6576656c2f73705f63616d706169676e2f73705f63616d706169676e2e7478740000
646174612f6c6576656c2f73705f63616d706169676e2f65335f63616d706169676e2e7478740000646174612f746578
7466696c652f63616d706169676e5f636f6d706c657465645f65332e74787400696d616765732f6d656e752f316c696e
652d62616467652d30000000696d616765732f6d656e752f65336c696e652d62616467652d3000006d656e75732f7361
76655f67616d655f65335f636f6d706c657465642e6d656e750000006d656e75732f736176655f67616d655f63616d70
6169676e5f636f6d706c657465642e6d656e7500
''')

def build_app(app):
    exe=bytearray(app);size,=struct.unpack_from('<I',exe,0x30)
    for at,old,new in PATCHES:
        o=at-BASE+HEAD
        if struct.unpack_from('<I',exe,o)[0]!=old:sys.exit(f'Unexpected code at {at:#x}')
        struct.pack_into('<I',exe,o,new)
    exe[HEAD+size:HEAD+size]=CODE
    for off in (0x30,0x6c,0x70):                     # code size, import and relocation offsets
        struct.pack_into('<I',exe,off,struct.unpack_from('<I',exe,off)[0]+len(CODE))
    struct.pack_into('<I',exe,0x18,sum(struct.unpack_from('<%dI'%((size+len(CODE))//4),exe,HEAD))&0xffffffff)
    return bytes(exe)

# ----------------------------------------------------------------------
# data.pak: add the E3 mission next to the retail files
# ----------------------------------------------------------------------
LVL='levels/sp_e3_pacific.tee'
def build_pak(retail,e3):
    rd,rr,ro=load(retail);ed,er,eo=load(e3)
    new={}                                               # hash -> (usize,flag,blob)
    names={}
    def put(name,data,comp=True):
        h=nh(name) if isinstance(name,str) else name
        names[h]=name
        if comp:
            z=zlib.compress(data,9)
            if len(z)>=len(data):comp=False
        new[h]=(len(data),int(comp),z if comp else data)
    def add(name,data,comp=True):
        assert nh(name) not in rr,('collision',name);put(name,data,comp)
    def raw(dst,srcn):
        c,u,f,o=er[nh(srcn)];assert nh(dst) not in rr,('collision',dst);names[nh(dst)]=dst
        new[nh(dst)]=(u,f,ed[o:o+c])
    Rg=lambda n:get(rd,rr[nh(n)]);Eg=lambda n:get(ed,er[nh(n)])
    SL=LVL.split('/')[1]
    raw(LVL,'levels/sp1_pantelleria.tee')
    raw('images/level_maps/e3_briefing.tc','images/level_maps/sp1_briefing.tc')
    raw('images/level_maps/ingame/E3-Pacific.tc','images/level_maps/ingame/Sp-1-Pantelleria.tc')
    for l in ('01-Intro','02-SP_briefing','03-SP_before','04-SP_won'):
        b=Eg(f'data/anim/{l}.lap')
        for m in sorted({x.strip() for x in re.findall(rb'Data\\anim\\img\\[\w. -]+?\.tc',b)}):
            n=m.decode();h=nh(n)
            if h in rr and get(rd,rr[h])==Eg(n):continue
            n2=n.replace('\\img\\','\\ie3\\')
            if nh(n2) not in new:raw(n2,n)
            b=b.replace(m,n2.encode())
        add(f'data/anim/{l}.lap',b)
        for x in ('dat','snd'):raw(f'data/anim/snd/{l}.{x}',f'data/anim/snd/{l}.{x}')
        s=re.search(r'filename (\S+)',Eg(f'data/anim/snd/{l}.dat').decode()).group(1).replace('\\\\','/')
        raw(s,s)
    nl=b'\r\n'
    def crlf(s):return s.replace('\r\n','\n').replace('\n','\r\n').encode('latin1')
    def append(name,txt):
        b=Rg(name);put(name,b.rstrip()+nl+nl+crlf(txt))
    append('data/level/sp_level_info.txt',f'''{LVL} 
	01-Intro
	02-SP_briefing
	02-SP_briefing
	03-SP_before
	data/textfile/briefing/e3_level_textscreen.txt 
	images/level_maps/e3_briefing.tc
	positions: 1
	0 220

''')
    append('data/level/sp_end_animations.txt',f'{LVL} \n04-SP_won\n\n')
    append('data/level/level_time.txt',f'{LVL} E3_Operation_Pacific\n')
    append('data/level/ingame_levelmaps.txt',f'{SL} E3-Pacific.tc 256')
    res=Eg('data/level/reserves.txt').decode();i=res.index('sp1_pantelleria.tee');j=res.index('sp2_');append('data/level/reserves.txt',res[i:j].replace('sp1_pantelleria.tee',SL))
    add('data/level/sp_campaign/e3_campaign.txt',Eg('data/level/sp_campaign/sp_campaign.txt').replace(b'sp1_pantelleria.tee',SL.encode()))
    add('data/textfile/briefing/e3_level_textscreen.txt',Eg('data/textfile/briefing/sp_level1_textscreen.txt').replace(b'id_0000',b'id_e300').replace(b'id_0001',b'id_e301'))
    add('data/textfile/campaign_completed_e3.txt',crlf('''<backGround images/menu/Bg.tc>

<header Campaign completed>

<softBadge OK OK>


<text id_e302>'''))
    add('menus/save_game_e3_completed.menu',crlf('''header E3_Trailer
badgeText Select Back

image -I0,0 -Pos0,0 -S -C
-TI:images/menu/Bg2.tc,(15,15,15,15) \\

alignedText(E3_mission_replay_info)
-I1,0 -Pos0,20 \\

button(Replay_mission) -I0,1 -Pos2,120
-Action:KEY_LEFT_ACTION:EXT(3),KEY_RIGHT_ACTION:EXT(11) \\

button(Exit) -I0,2 -Pos2,140
-Action:KEY_LEFT_ACTION:EXT(10),KEY_RIGHT_ACTION:EXT(11) \\

efxMove(-80,0,0,0) -I0,0 -C \\
softBadge(LEFT) -S \\

efxMove(80,0,0,0) -I0,0 -C \\
softBadge(RIGHT) -S \\

'''))
    put('build.dat',b'v1.05 Complete Edition',False)
    def badge(b):                                        # keep only the E3 badge from the demo logo
        t,w,h,n=struct.unpack_from('<4H',b);p=16;out=b''
        for y in range(h):
            x=0;row=[0]*w
            while x<w:
                if b[p]==255 and b[p+1]==255:p+=2;break
                x+=b[p];c=b[p+1];p+=2
                for part in (0,1):
                    if part:c,=struct.unpack_from('<H',b,p);p+=2
                    row[x:x+c]=struct.unpack_from('<%dH'%c,b,p);p+=2*c;x+=c
            k=[i for i in range(w) if row[i]>>12 and i>=125 and y<50]
            if not k:out+=b'\xff\xff';continue
            i,j=k[0],k[-1]+1
            out+=bytes([i,j-i])+struct.pack('<%dH'%(j-i),*row[i:j])+b'\0\0'
            if j<w:out+=bytes([w-j,0,0,0])
        out+=b'\0\0'
        return struct.pack('<4HII',t,w,h,n,len(out)+4,len(out))+out
    mm=Rg('menus/mainmenu.menu').decode().replace('\r','')
    mm=mm.replace('image -I0,5','image -I0,6')
    a='image -I0,0 -Pos0,0 -S -C\n-TI:images/menu/Bg.tc,(15,15,15,15) \\';assert a in mm
    mm=mm.replace(a,'image -I77,0 -Pos0,0 -S -C\n-TI:images/menu/Bg.tc,(15,15,15,15) -TA:images/menu/Bg-e3.tc,(15,15,15,15) \\\n\nimage -I78,0 -Pos3,0 -S -C -TA:images/menu/e3-badge.tc,(15,15,15,15) \\')
    add('images/menu/e3-badge.tc',badge(Eg('images/menu/logo.tc')))
    raw('images/menu/Bg-e3.tc','images/menu/Bg-special.tc');raw('images/menu/e3line-badge-01.tc','images/menu/1line-badge-01.tc')
    btn=lambda n,i,y,e:f'button({n}) -I0,{i} -Pos2,{y} -C \n-Action:KEY_LEFT_ACTION:EXT({e}),KEY_RIGHT_ACTION:EXT(0) \\\n\n'
    i=mm.index('button(Start_game)');j=mm.index('efxMove(-80')
    mm=mm[:i]+btn('Start_game',1,109,1)+btn('E3_Demo',2,125,4)+btn('Options',3,140,2)+btn('N-Gage_Arena',4,156,3)+btn('Quit',5,171,0)+mm[j:]
    put('menus/mainmenu.menu',crlf(mm))
    en=get(ed,er[0x26dcb0b0]).decode('latin1')
    def tr(k):
        i=en.index('\n'+k+'\t:=\t')+1;v=en[i+len(k)+4:];return v[:v.index('\t|')]
    def ents(t):
        r={}
        for e in t.replace('\r\n','\n').split('|'):
            if ':=' in e:
                a,b=e.split(':=',1);r.setdefault(a.strip(),b.strip())
        return r
    ED=ents(en);CC=next(v for k,v in ED.items() if k.startswith('Campaign completed. Use save game option'))
    # wording that changes while the E3 mission is being played (demo's own English text)
    W=['Saving continue','saving continue','Saving continue.','Skill Level Info','Exit and Save','Campaign completed','Campaign end','CAMPAIGN LOST','CAMPAIGN WON',
       'Campaign successful','Create campaign','End mission','Loading...','Mission Statistics','Mission statistics','Replay mission','Replay campaign','Save game','Start game','Start Game',
       'Game is not saved. Are you sure you want to exit the game?','Successfully complete soloplayer to unlock medium and hard difficulty levels for the soloplayer',
       'Create Soloplayer game','id_0300','id_0301']+['id_%04d'%i for i in range(117,155)]
    W+=[k for k in ED if k.startswith("Choosing 'Exit and Save'") or k.startswith('Mission failed! Press') or k.startswith('You can always watch tutorial')]
    T=[('id_e300',tr('id_0000')),(SL,tr('sp1_pantelleria.tee')),('id_e301',tr('id_0001')),
       ('id_e302',tr('Campaign is succesfully played thru. Use save game option to access rewards afterwards!')),
       ('E3 mission replay info',tr('Campaign completed. Use save game option to access the rewards.') if '\nCampaign completed. Use save game option to access the rewards.\t' in en else CC),
       ('E3 Operation Pacific',tr('Pantelleria Summer 1943')),('E3 Demo',tr('Start game')),('E3 Trailer','E3 Trailer')]
    langs=[h for h in rr if rr[h][1]>90000 and get(rd,rr[h]).count(b'\t:=\t')>200];assert len(langs)==6
    for h in langs:
        b=get(rd,rr[h]);parts=b.split(b'|');done=set()
        for i,q in enumerate(parts):
            if b':=' not in q:continue
            k,v=q.split(b':=',1);k=k.strip().decode('latin1');v0=v.strip().replace(b'\r\n',b'\n').decode('latin1')
            if k in W and k in ED and v0!=ED[k]:
                parts[i]=q.rstrip()+b'\x01'+ED[k].replace('\n','\r\n' if b'\r\n' in b else '\n').encode('latin1')+b'\t';done.add(k)
        b=b'|'.join(parts)
        e=nl if b'\t|\r\n' in b else b'\n'
        put(h,b''.join(k.encode()+b'\t:=\t'+v.replace('\r\n','\n').encode('latin1').replace(b'\n',e)+b'\t|'+e for k,v in T)+b)
    order=ro+[h for h in new if h not in rr]
    base=8+17*len(order);pos=base;tab=b'';body=[]
    for h in order:
        if h in new:u,f,bl=new[h]
        else:
            c,u,f,o=rr[h];bl=rd[o:o+c]
        tab+=struct.pack('<IIIBI',h,len(bl),u,f,pos);body.append(bl);pos+=len(bl)
    print(f'  {sum(h not in rr for h in new)} files added, {sum(h in rr for h in new)} edited')
    return struct.pack('<II',base,len(order))+tab+b''.join(body)

# ----------------------------------------------------------------------
README=r'''==============================================================
   PATHWAY TO GLORY: IKUSA ISLANDS
   v1.05 Complete Edition                       Nokia N-Gage
==============================================================

   Retail game + exclusive E3 2005 demo mission, in one build
   Created by RazvanG  -  github.com/razvang-dev


ABOUT THE GAME
--------------------------------------------------------------
Pathway to Glory: Ikusa Islands is a turn-based World War II
tactics game for the Nokia N-Gage. It was developed by RedLynx,
published by Nokia and released in November 2005 as the sequel
to Pathway to Glory (2004). This time the fight moves to the
Pacific, where you lead a small squad of soldiers with different
specialities: snipers, medics, mortarmen, radio operators and
heavy weapons.

  Platform      Nokia N-Gage / N-Gage QD
  Developer     RedLynx
  Publisher     Nokia
  Released      November 2005
  Genre         Turn-based tactics
  Solo          10-mission campaign
  Multiplayer   Up to 6 players: Hot Seat, Bluetooth and
                N-Gage Arena (Nokia's online service)


ABOUT THE COMPLETE EDITION
--------------------------------------------------------------
Before release, Nokia had a demo build for the E3 2005 trade
show. It contains a mission, "Operation Pacific", set on an
island map that did not make it into the retail game.

The Complete Edition puts that mission inside the full retail
game, with its own button in the main menu.


FEATURES
--------------------------------------------------------------
  * The full retail game, v1.05
  * The E3 2005 mission as a separate main menu option
  * The demo's own intro, briefing and victory films with audio
  * The demo's own maps, briefing text and 3 airstrikes
  * A menu that changes with your choice: highlight "Start E3
    Trailer" and the demo's background, grey buttons and E3
    badge appear
  * The right wording for each version: "Loading E3 Trailer..."
    in the demo mission, the normal texts in the retail game
  * "v1.05 Complete Edition" on the first splash screen


INSTALLING (EKA2L1 EMULATOR)
--------------------------------------------------------------
You need EKA2L1 with an N-Gage device already set up in it.
Guide: https://eka2l1.github.io/quickstart/ngage

  1. Back up your saves if you have played another version.
  2. Extract this zip. You get this file and one game folder.
  3. Mount the game folder, the one that has "system" in it:

       Android   upper-right menu > Mount MMC/SD card
       Desktop   File > Mount game card dump > Folder

  4. Start Pathway to Glory from the app list.

Keep the game folder's name. If your dump has an MMC ID, it is
in the name, and the emulator can read it from there.

Game does not start? Check that you picked the folder that
CONTAINS "system", not the "system" folder itself. If it still
fails, enter your card's MMC ID in the emulator's settings.


HOW TO PLAY
--------------------------------------------------------------
  Start game          The normal retail game
  Start E3 Trailer    The E3 2005 demo mission
  Options             Settings
  N-Gage Arena        Nokia's online service (no longer running)
  Quit                Leave the game

For the E3 mission you create a player and pick a squad, as in a
normal solo game. When it ends you can replay it or exit to the
main menu.


GOOD TO KNOW
--------------------------------------------------------------
  * "Exit E3 Trailer" saves your game. It shares the Continue
    slot with the retail solo campaign, so it can replace a
    retail Continue save.
  * Finishing the E3 mission does not unlock the retail
    difficulty levels or overwrite the retail autosave.
  * Weapons and soldiers use retail v1.05 balance, so the
    mission may feel a little different from the 2005 demo.
  * The E3 texts are in English in every language, because the
    demo was only in English. They are kept as written in 2005,
    typos included.
  * Resuming a saved E3 mission may briefly show the retail
    "Loading..." text.


TECHNICAL SUMMARY
--------------------------------------------------------------
Two retail files are changed, both in system\apps\6r82:

  6r82.app   Added code for the menu button, the menu look, the
             E3 mission start and the wording switch
  data.pak   48 files added and 13 edited. The other 7,057
             retail files are unchanged


CREDITS
--------------------------------------------------------------
  Complete Edition    RazvanG  (github.com/razvang-dev)
  Original game       RedLynx (developer), Nokia (publisher)

This is an unofficial, non-commercial fan project. It is not
made, approved or supported by Nokia or RedLynx. Pathway to
Glory, N-Gage and Nokia are trademarks of their respective
owners, and all original game content belongs to them.
'''

def main():
    ap=argparse.ArgumentParser(description='Build the Pathway to Glory: Ikusa Islands Complete Edition from your own dumps.')
    ap.add_argument('dumps',nargs='*',help='retail v1.05 and E3 2005 demo dumps (.zip or folder), any order')
    ap.add_argument('-o','--output',default=None,help='output zip (default: '+OUTPUT+', next to this script)')
    a=ap.parse_args()
    out=a.output or os.path.join(os.path.dirname(os.path.abspath(__file__)),OUTPUT)
    print('Checking dumps...');retail,e3=pick_dumps(a.dumps)
    if any(os.path.abspath(out)==os.path.abspath(d.path) for d in (retail,e3)):sys.exit('The output file cannot be one of the dumps.')
    print('Building...')
    made={APP:build_app(retail.read(APP)),PAK:build_pak(retail.read(PAK),e3.read(PAK))}
    mmc=retail.mmc_id();folder=GAME+(f' (MMC-ID {mmc})' if mmc else '')
    print('Writing zip...');now=time.localtime()[:6];tmp=out+'.part'
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        def put(name,data):
            i=zipfile.ZipInfo(name,now);i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o644<<16;z.writestr(i,data)
        put('README.txt',README.replace('\n','\r\n').encode('ascii'))
        for low,(rel,_) in sorted(retail.files.items()):put(folder+'/'+rel,made.get(low) or retail.read(low))
    os.replace(tmp,out)
    print('Done:',out)
    if not mmc:print('Note: no MMC ID found in the retail dump name. If the game does not start, set the ID in your emulator.')

if __name__=='__main__':
    main()

# ----------------------------------------------------------------------
# Source of CODE (ARM, for reference)
# ----------------------------------------------------------------------
# disp:                       @ main menu: r0=action, r7=game, r6=&selection, r8=0
#     cmp r0,#4
#     beq e3
#     cmp r0,#3
#     b 0x100c26b4
# e3: ldr r0,[r7,#4]
#     ldr r3,[r0]
#     ldr ip,[r3,#0x10]
#     mov lr,pc
#     bx ip
#     mov r0,#0x490
#     add r0,r0,#4
#     bl 0x101908bc           @ operator new
#     cmp r0,#0
#     beq e3done
#     bl 0x10073a08           @ launcher ctor
#     mov r4,r0
#     mov r3,#1
#     strb r3,[r4,#0x1d]      @ mark as E3 session
#     mov r2,#1
#     bl mode
#     ldr r3,[r4]
#     ldr ip,[r3,#0x14]       @ "new solo game"
#     mov lr,pc
#     bx ip
#     mov r0,r4
#     ldr r3,[r4]
#     mov r1,#3
#     ldr ip,[r3,#0x44]       @ delete
#     mov lr,pc
#     bx ip
# e3done:
#     bl 0x10051e94
#     bl 0x10150118
#     bl 0x1015a4dc
#     mov r3,#2
#     str r8,[r6]
#     str r3,[r6,#4]
#     b 0x100c27ec
# level:                      @ r7=launcher -> r1=first level name
#     ldrb r1,[r7,#0x1d]
#     cmp r1,#0
#     adrne r1,s_e3lvl
#     adreq r1,s_lvl
#     bx lr
# mode:                       @ r2: 0 retail / 1 E3 wording (stored behind the language object)
#     push {r0,r1,r2,r3,ip,lr}
#     bl 0x10051e94
#     bl 0x101501dc
#     ldr r2,[sp,#8]
#     cmp r2,#0
#     movne r2,#0xe3
#     str r2,[r0,#0x28]
#     pop {r0,r1,r2,r3,ip,lr}
#     bx lr
# dtor:                       @ any solo session ends -> retail wording
#     mov r2,#0
#     str lr,[sp,#-4]!
#     bl mode
#     ldr lr,[sp],#4
#     push {r4,r5,r6,r7,r8,lr}
#     b 0x10073ab8
# top:                        @ main menu (re)opens
#     str lr,[sp,#-4]!
#     mov r2,#0
#     bl mode
#     ldr lr,[sp],#4
#     ldr r0,[sp,#4]
#     bx lr
# pick:                       @ r0=result, r1=stored text, r8=language object
#     ldr r2,[r1]
# p1: ldrb r3,[r2],#1
#     cmp r3,#0
#     beq 0x10055dd4          @ single wording: plain copy
#     cmp r3,#1
#     bne p1
#     ldr r3,[r8,#0x28]
#     cmp r3,#0xe3
#     moveq r1,r2
#     beq 0x10055a90          @ E3 half
#     push {r4,lr}
#     sub r4,r2,#1
#     mov r3,#0
#     strb r3,[r4]
#     ldr r1,[r1]
#     bl 0x10055a90           @ retail half
#     mov r3,#1
#     strb r3,[r4]
#     pop {r4,lr}
#     bx lr
# camp:                       @ sb=campaign, [sp,#0x20]=level name -> r1=campaign file
#     ldr r1,[sp,#0x20]
#     ldr r1,[r1]
# c1: ldrb r2,[r1],#1
#     cmp r2,#0
#     beq c2
#     cmp r2,#0x65
#     ldrbeq r2,[r1]
#     cmpeq r2,#0x33
#     ldrbeq r2,[r1,#1]
#     cmpeq r2,#0x5f
#     bne c1
#     mov r2,#1
# c2: strb r2,[sb,#7]
#     str lr,[sp,#-4]!
#     bl mode
#     ldr lr,[sp],#4
#     cmp r2,#0
#     adrne r1,s_e3camp
#     adreq r1,s_camp
#     bx lr
# unlock:                     @ r0=campaign: no global unlock from the E3 mission
#     ldrb ip,[r0,#7]
#     cmp ip,#0
#     bxne lr
#     b 0x1013f8d4
# autosave:                   @ EQ -> write retail autosave
#     cmp r5,#1
#     bxne lr
#     ldrb ip,[r8,#7]
#     cmp ip,#0
#     bx lr
# finish:                     @ r4=campaign finished; bit1 = E3
#     ands r4,r4,#0xff
#     bxeq lr
#     ldrb ip,[r8,#7]
#     cmp ip,#0
#     orrne r4,r4,#2
#     bx lr
# text:                       @ campaign completed text
#     ldrb r3,[r5,#0x10]
#     tst r3,#2
#     ldreq r3,[r5,#0x14]
#     bxeq lr
#     mov r0,r6
#     adr r1,s_e3txt
#     b 0x10110fd4
# menu:
#     ldrb r1,[r5,#0x10]
#     tst r1,#2
#     adrne r1,s_e3menu
#     adreq r1,s_menu
#     bx lr
# focus:                      @ r6=menu, r4=newly highlighted widget
#     str r4,[r6,#0x24]
#     push {r4,r5,r6,r7,r8,lr}
#     sub sp,sp,#8
#     mov r3,#77              @ background marked -I77,0 : only in the main menu
#     mov r2,#0
#     str r3,[sp]
#     str r2,[sp,#4]
#     mov r0,r6
#     mov r1,sp
#     bl 0x1011a158
#     subs r5,r0,#0
#     beq f9
#     mov r2,#0
#     mov r3,#2               @ E3 Demo button is -I0,2
#     str r2,[sp]
#     str r3,[sp,#4]
#     mov r0,r6
#     mov r1,sp
#     bl 0x1011a158
#     cmp r0,r4
#     moveq r7,#1
#     movne r7,#0
#     ldrb r3,[r5,#0x20]
#     cmp r3,r7
#     beq f9
#     strb r7,[r5,#0x20]      @ background: normal / active picture
#     mov r3,#78              @ E3 badge marked -I78,0
#     mov r2,#0
#     str r3,[sp]
#     str r2,[sp,#4]
#     mov r0,r6
#     mov r1,sp
#     bl 0x1011a158
#     cmp r0,#0
#     strbne r7,[r0,#0x20]
#     mov r3,#0
#     str r3,[sp]
#     mov r8,#1
# f1: str r8,[sp,#4]
#     mov r0,r6
#     mov r1,sp
#     bl 0x1011a158
#     subs r4,r0,#0
#     beq f2
#     sub r0,r4,#0x5c
#     strb r7,[r0,#0x59]      @ button skin flag
#     ldr r5,[r4,#0x1c]
#     mov r3,#0
#     str r3,[r4,#0x1c]       @ same plate variant as at creation
#     bl 0x10021310
#     str r5,[r4,#0x1c]
# f2: add r8,r8,#1
#     cmp r8,#5
#     ble f1
# f9: add sp,sp,#8
#     pop {r4,r5,r6,r7,r8,lr}
#     bx lr
# skin:                       @ r6=button -> r1=plate file prefix
#     ldrb r1,[r6,#0x59]
#     cmp r1,#0
#     adrne r1,s_e3plate
#     adreq r1,s_plate
#     bx lr
# String constants follow the code: the s_* labels above are file names.
