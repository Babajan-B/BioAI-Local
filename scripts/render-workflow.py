"""Render a self-contained, animated BioAI-Local figure with Pillow.
Labels/icons are static; only the connector pulses move.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

OUT=Path(__file__).resolve().parents[1]/"bioai/static"
FONT="/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD="/System/Library/Fonts/Supplemental/Arial Bold.ttf"
INK="#183848"; MUTED="#506c79"; BORDER="#dce7ec"
LANES=[
    ("LOCAL AI","#087e82","#edf8f6",
     [("Research question","Biology & coding tasks","query"),("Local AI models","Research assistant / Code Studio","chip"),("Answers & scripts","Explanations; Python, R, Bash","code")]),
    ("LITERATURE","#3979a8","#eff6fc",
     [("Public search terms","Non-identifying queries","search"),("PubMed","Online literature retrieval","book"),("Scientific references","PMIDs, abstracts, titles","document")]),
    ("DOCUMENT RAG","#795baa","#f4eff9",
     [("Local documents","PDF, TXT, MD, CSV","documents"),("BM25 + local AI","Retrieve and interpret evidence","database"),("Grounded answers","Source and page references","check")]),
    ("BIOINFORMATICS","#ad762c","#fcf5e9",
     [("Research data","FASTA, VCF, CSV","dna"),("Deterministic tools","Sequence calculations & plotting","calc"),("Results & figures","JSON summaries, PNG charts","chart")]),
]

def font(n,b=False): return ImageFont.truetype(BOLD if b else FONT,n)
def line(d,pts,c,w=3): d.line(pts,fill=c,width=w,joint="curve")
def poly(d,pts,c): d.polygon(pts,fill=c)
def txt(d,xy,t,size,col=INK,b=False,anchor=None): d.text(xy,t,font=font(size,b),fill=col,anchor=anchor)
def wrapped(d,text,xy,maxw,size,col=MUTED,b=False,leading=5):
    f=font(size,b);x,y=xy;cur="";lines=[]
    for word in text.split():
        test=(cur+" "+word).strip()
        if cur and d.textlength(test,font=f)>maxw:
            lines.append(cur);cur=word
        else:cur=test
    if cur:lines.append(cur)
    for l in lines: d.text((x,y),l,font=f,fill=col);y+=size+leading
    return y

def icon(d,x,y,kind,c,bg,sz=74):
    d.rounded_rectangle((x,y,x+sz,y+sz),radius=16,fill=bg)
    k=sz/64
    def p(a,b):return(x+a*k,y+b*k)
    def ln(points,w=3):line(d,[p(*v) for v in points],c,max(2,int(w*k)))
    def rect(a,b,e,f,r=2):d.rounded_rectangle((*p(a,b),*p(e,f)),radius=r*k,outline=c,width=max(2,int(2.8*k)))
    def circ(a,b,r):d.ellipse((*p(a-r,b-r),*p(a+r,b+r)),outline=c,width=max(2,int(2.8*k)))
    if kind=="query":
        rect(11,13,53,42,7);ln([(23,42),(18,51),(32,43)]);ln([(20,24),(44,24)]);ln([(20,32),(38,32)])
    elif kind=="chip":
        rect(15,15,49,49,6);rect(23,23,41,41,3)
        for v in (22,32,42):
            ln([(v,8),(v,15)]);ln([(v,49),(v,56)]);ln([(8,v),(15,v)]);ln([(49,v),(56,v)])
        txt(d,p(32,32),"AI",int(13*k),c,True,"mm")
    elif kind=="code":
        ln([(24,21),(12,32),(24,43)]);ln([(40,21),(52,32),(40,43)]);ln([(36,14),(28,50)])
    elif kind=="search":
        circ(27,26,13);ln([(37,36),(51,50)],5)
    elif kind=="book":
        ln([(32,18),(24,12),(10,12),(10,48),(24,48),(32,53),(40,48),(54,48),(54,12),(40,12),(32,18),(32,53)])
        ln([(17,23),(25,23)]);ln([(40,23),(47,23)]);ln([(17,32),(25,32)]);ln([(40,32),(47,32)])
    elif kind in ("document","documents","check"):
        if kind=="documents": rect(17,8,52,48,3);rect(8,17,43,56,3);ls=8
        else:rect(14,10,50,54,4);ls=14
        if kind=="check":
            ln([(22,33),(29,40),(43,24)],4)
        else:
            for v in (27,34,41):ln([(ls+7,v),(ls+26,v)],2)
    elif kind=="database":
        d.ellipse((*p(11,10),*p(53,26)),outline=c,width=3)
        ln([(11,18),(11,46)]);ln([(53,18),(53,46)])
        for v in (30,46):d.arc((*p(11,v-8),*p(53,v+8)),0,180,fill=c,width=3)
    elif kind=="dna":
        pts1=[];pts2=[]
        for i in range(41):
            yy=10+i*1.1; vv=13*math.sin(i*math.pi/20)
            pts1.append((32+vv,yy));pts2.append((32-vv,yy))
        for i in range(4,40,6): ln([pts1[i],pts2[i]],2)
        ln(pts1);ln(pts2)
    elif kind=="calc":
        rect(15,9,49,54,4);rect(21,15,43,25,2)
        for a in (23,32,41):
            for b in (33,43):circ(a,b,2.2)
    elif kind=="chart":
        ln([(12,12),(12,52),(54,52)])
        for a,b in [(20,34),(32,24),(44,15)]:d.rounded_rectangle((*p(a,b),*p(a+7,49)),radius=2,fill=c)

def node(d,box,n,color,bg,wide):
    x,y,w,h=box
    d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill="white",outline=BORDER,width=2)
    if wide:
        sz=65;icon(d,x+18,y+(h-sz)//2,n[2],color,bg,sz)
        xx=x+99; yy=y+24
        yy=wrapped(d,n[0],(xx,yy),w-110,24,INK,True,3)+6
        wrapped(d,n[1],(xx,yy),w-112,19,MUTED,False,4)
    else:
        sz=52;icon(d,x+17,y+(h-sz)//2,n[2],color,bg,sz)
        xx=x+81; yy=y+12
        yy=wrapped(d,n[0],(xx,yy),w-92,28,INK,True,3)+3
        wrapped(d,n[1],(xx,yy),w-92,21,MUTED,False,3)

def connector(d,a,b,c):
    x1,y1=a;x2,y2=b
    line(d,[a,b],c,3)
    if y1==y2: poly(d,[(x2,y2),(x2-12,y2-7),(x2-12,y2+7)],c)
    else:poly(d,[(x2,y2),(x2-7,y2-12),(x2+7,y2-12)],c)

def layout(wide):
    paths=[]
    if wide:
        W,H=1500,900;im=Image.new("RGB",(W,H),"#fbfcfd");d=ImageDraw.Draw(im)
        xs=(32,562,1092);ww=376
        for x,t in zip(xs,("RESEARCH INPUT","PROCESSING","RESEARCH OUTPUT")):
            txt(d,(x+ww/2,25),t,20,MUTED,True,"mt")
        for i,(label,c,bg,nodes) in enumerate(LANES):
            y=67+i*171
            d.rounded_rectangle((16,y-7,W-16,y+147),radius=22,fill=bg)
            txt(d,(32,y+3),label,17,c,True)
            boxes=[(x,y+30,ww,107) for x in xs]
            for box,n in zip(boxes,nodes):node(d,box,n,c,bg,True)
            for j in range(2):
                a=(xs[j]+ww+12,y+83);b=(xs[j+1]-12,y+83)
                connector(d,a,b,c);paths.append((a,b,c))
        y=770
        d.rounded_rectangle((238,y,1262,872),radius=22,fill="#e8f5f0",outline="#c8e1d5",width=2)
        icon(d,265,y+16,"check","#087e82","#d5ebe2",70)
        txt(d,(355,y+22),"RESEARCHER REVIEW",25,"#1b6255",True)
        txt(d,(355,y+58),"Verify scientific claims, code, evidence and numerical results before use.",21,MUTED)
    else:
        W,H=1020,1350;im=Image.new("RGB",(W,H),"#fbfcfd");d=ImageDraw.Draw(im)
        cardW=489;cardH=590
        for i,(label,c,bg,nodes) in enumerate(LANES):
            x=14+(i%2)*503;y=16+(i//2)*610
            d.rounded_rectangle((x,y,x+cardW,y+cardH),radius=20,fill=bg,outline=BORDER,width=1)
            txt(d,(x+cardW/2,y+22),label,23,c,True,"mt")
            boxes=[]
            for j,n in enumerate(nodes):
                yy=y+65+j*169
                txt(d,(x+25,yy-3),("INPUT","PROCESSING","OUTPUT")[j],16,c,True)
                box=(x+18,yy+22,cardW-36,113);boxes.append(box); node(d,box,n,c,bg,False)
            for j in (0,1):
                a=(x+cardW/2,boxes[j][1]+boxes[j][3]+4);b=(x+cardW/2,boxes[j+1][1]-27)
                connector(d,a,b,c);paths.append((a,b,c))
        y=1240
        d.rounded_rectangle((14,y,W-14,H-12),radius=18,fill="#e8f5f0",outline="#c8e1d5",width=2)
        txt(d,(W/2,y+18),"RESEARCHER REVIEW",26,"#1b6255",True,"mt")
        txt(d,(W/2,y+57),"Verify outputs, sources, calculations and code.",22,MUTED,False,"mt")
    return im,paths

def render(name,wide):
    base,paths=layout(wide)
    base.save(OUT/(name+".png"),optimize=True)
    frames=[]
    # Directional pulses travel along each connector; text, nodes and icons never move.
    for k in range(24):
        im=base.copy();d=ImageDraw.Draw(im)
        for ix,(a,b,c) in enumerate(paths):
            t=(k/24+ix*.13)%1
            for off,r in ((0,6),(.24,4)):
                f=(t-off)%1; x=a[0]+f*(b[0]-a[0]);y=a[1]+f*(b[1]-a[1])
                d.ellipse((x-r,y-r,x+r,y+r),fill="white",outline=c,width=2)
        frames.append(im)
    frames[0].save(OUT/(name+".webp"),save_all=True,append_images=frames[1:],duration=85,loop=0,lossless=True,method=3)
    with Image.open(OUT/(name+".webp")) as result:print(name,result.size,result.n_frames,"frames")

if __name__=="__main__":
    render("workflow-wide",True);render("workflow-compact",False)
