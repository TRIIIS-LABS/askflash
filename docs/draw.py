"""Make the two moving drawings for the README. Text is drawn as outlines, so it looks the same everywhere.

    python docs/draw.py
"""
import sys,math
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'3d-files/drawings'));sys.dont_write_bytecode=True
from sheet import Sheet,PAPER,INK,YELLOW,GRAY,LINE
MARK=[]
import re
src=(R/'3d-files/case.py').read_text();m=re.search(r'^MARK = (\[.*?\])\n',src,re.S|re.M);MARK=eval(m.group(1))
def starpath(k):return 'M'+'L'.join(f'{(a-49.5)*.215*k:.2f} {(b-48.5)*.215*k:.2f}' for a,b in MARK)+'Z'
def anim(attr,values,times,dur,extra=''):return f'<animate attributeName="{attr}" values="{";".join(map(str,values))}" keyTimes="{";".join(map(str,times))}" dur="{dur}s" repeatCount="indefinite"{extra}/>'
def spin(dur,x=0,y=0):return f'<animateTransform attributeName="transform" type="rotate" from="0 {x} {y}" to="360 {x} {y}" dur="{dur}s" repeatCount="indefinite"/>'
def star(s,x,y,k,dur=9):s.out.append(f'<g transform="translate({x} {y})"><path d="{starpath(k)}" fill="{YELLOW}" stroke="{YELLOW}" stroke-width="{1.29*k:.2f}" stroke-linejoin="round">{spin(dur)}</path></g>')
def pack(s,path,a,b,color=YELLOW):
    """Something that travels along an arrow during part a to b of the loop."""
    e=.012;s.out.append(f'<g opacity="0"><circle r="17" fill="{color}" stroke="{INK}" stroke-width="4"/><animateMotion path="{path}" keyPoints="0;0;1;1" keyTimes="0;{a};{b};1" calcMode="linear" dur="{T}s" repeatCount="indefinite"/>'+anim('opacity',[0,0,1,1,0,0],[0,a,round(a+e,3),round(b-e,3),b,1],T)+'</g>')
T=8
def how(path):
    s=Sheet(1200,580,'How it works. You talk to the iPhone app. It sends the recording to the helper on your Mac. The helper asks your own AI, such as Claude or Codex, to write a small program. The app shows it first and then sends it to the Askflash over Wi-Fi')
    y=220
    def arrow(x0,x1,yy,text,below=False):
        s.line(x0,yy,x1+(-12 if x1>x0 else 12),yy,INK,5);s.tip(x1,yy,0 if x1>x0 else math.pi,22)
        for i,row in enumerate(text):s.text((x0+x1)/2,yy+(34+i*28 if below else -34-(len(text)-1-i)*28),row,22)
    s.circle(160,y,98,'#ffffff',width=5);s.circle(160,y,78,INK,'none',0);star(s,160,y,3.7)
    s.rect(405,y-125,130,250,26,INK,INK,5);s.rect(415,y-115,110,230,18,'#ffffff','none',0);s.circle(470,y-20,34,INK,'none',0);star(s,470,y-20,1.7);s.rect(432,y+56,76,28,14,YELLOW,'none',0)
    s.rect(745,y-90,230,150,14,INK,INK,5);s.rect(757,y-78,206,126,6,'#ffffff','none',0);s.path(f'M728 {y+66}H992L978 {y+88}H742Z',fill=INK)
    for i,w in enumerate((120,84,148,60)):
        a=.2+i*.07;s.out.append(f'<rect x="777" y="{y-58+i*25}" width="{w}" height="11" rx="5" fill="{YELLOW if i==2 else LINE}">'+anim('width',[w,w,0,0,w,w],[0,.16,.18,round(a,3),round(a+.06,3),1],T)+'</rect>')
    arrow(541,738,y-34,['your voice']);arrow(738,541,y+22,['small program'],True);arrow(399,266,y,['over your','Wi-Fi'])
    s.out.append(f'<path d="M860 {y+96}V{y+172}" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-dasharray="2 12" fill="none"><animate attributeName="stroke-dashoffset" from="14" to="0" dur=".7s" repeatCount="indefinite"/></path>')
    s.rect(690,y+180,340,66,33,YELLOW,INK,4);s.text(860,y+213,'Your own AI',26)
    for x,rows in ((160,['Askflash','runs the program']),(470,['iPhone app','shows it to you first'])):s.lines(x,y+172,rows,28,'middle')
    s.lines(1010,y-40,['Your Mac','the helper','runs here'],28);s.text(600,540,'No Askflash server and no Askflash account. You use your own.',24,color=GRAY)
    pack(s,f'M548 {y-34}H722',.04,.17);pack(s,f'M730 {y+22}H557',.52,.65);pack(s,f'M392 {y}H282',.74,.86)
    s.save(path)
def setup(path):
    D=11;rows=['Looks at what is already on your Mac','Sets up the Askflash helper','Puts the software on the round screen','Puts the app on your iPhone','Connects them all']
    s=Sheet(1200,560,'What your AI does after you paste the prompt: '+', '.join(r[0].lower()+r[1:] for r in rows)+'. Then you say what you want.')
    s.rect(60,46,1080,468,34,INK,'none',0)
    for i in range(3):s.circle(104+i*30,86,8,'#5c5e62','none',0)
    s.text(600,87,'Your AI does the rest',24,color='#b9bbbf')
    for i,r in enumerate(rows):
        yy=156+i*56;a=round(.05+i*.13,3);b=round(a+.10,3)
        s.out.append('<g opacity="1">'+anim('opacity',[0,0,1,1],[0,a,round(a+.015,3),1],D));s.text(170,yy,r,30,'start','#ffffff')
        s.out.append(f'<g><path d="M106 {yy+1}l9 10 19 -22" stroke="{YELLOW}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none" stroke-dasharray="46" stroke-dashoffset="0">'+anim('stroke-dashoffset',[46,46,0,0],[0,b,round(b+.03,3),1],D)+'</path></g>')
        s.out.append(f'<g opacity="0" transform="translate(120 {yy})"><path d="{starpath(1.35)}" fill="{YELLOW}">{spin(2.4)}</path>'+anim('opacity',[0,0,1,1,0,0],[0,a,round(a+.01,3),b,round(b+.01,3),1],D)+'</g></g>')
    s.out.append(f'<g transform="translate(920 290)"><g>'+f'<animateTransform attributeName="transform" type="scale" values="1;1;1.18;.96;1;1" keyTimes="0;.74;.765;.79;.81;1" dur="{D}s" repeatCount="indefinite"/><path d="{starpath(7.4)}" fill="{YELLOW}" stroke="{YELLOW}" stroke-width="9" stroke-linejoin="round">{spin(14)}</path></g></g>')
    a=.74;s.out.append('<g opacity="1">'+anim('opacity',[0,0,1,1],[0,a,a+.02,1],D));s.rect(100,436,560,54,27,YELLOW,'none',0);s.text(380,463,'Now say what you want it to be',27);s.out.append('</g>')
    s.save(path)
how(R/'docs/how-it-works.svg');setup(R/'docs/setup.svg')
