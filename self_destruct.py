#!/usr/bin/env python3
"""A theatrical countdown that cannot reach zero. Visual effect only."""
import argparse
import base64
import functools
import zlib
import curses
import math
import random
import textwrap
import time

# Five-pixel stencil lettering; all other space is black.
FONT = {
    'S': ['11111','10000','11111','00001','11111'],
    'E': ['11111','10000','11110','10000','11111'],
    'L': ['10000','10000','10000','10000','11111'],
    'F': ['11111','10000','11110','10000','10000'],
    'D': ['11110','10001','10001','10001','11110'],
    'T': ['11111','00100','00100','00100','00100'],
    'R': ['11110','10001','11110','10100','10011'],
    'U': ['10001','10001','10001','10001','11111'],
    'C': ['11111','10000','10000','10000','11111'],
    'I': ['11111','00100','00100','00100','11111'],
    'N': ['10001','11001','10101','10011','10001'],
    ':': ['00000','00100','00000','00100','00000'],
    '.': ['00000','00000','00000','00000','00100'],
    ' ': ['00000']*5,
    '0': ['11111','10001','10001','10001','11111'],
    '1': ['00100','01100','00100','00100','01110'],
    '2': ['11111','00001','11111','10000','11111'],
    '3': ['11111','00001','01111','00001','11111'],
    '4': ['10001','10001','11111','00001','00001'],
    '5': ['11111','10000','11111','00001','11111'],
    '6': ['11111','10000','11111','10001','11111'],
    '7': ['11111','00001','00010','00100','01000'],
    '8': ['11111','10001','11111','10001','11111'],
    '9': ['11111','10001','11111','00001','11111'],
}

DEFAULT_JUMP_BEFORE = 5.0

class Countdown:
    """Monotonic countdown, with adjustable whole-minute jumps."""
    def __init__(self, now, minutes=None, rng=None, *, start_seconds=None,
                 jump_before=DEFAULT_JUMP_BEFORE, jump_minutes=(1,3)):
        if minutes is not None and (type(minutes) is not int or not 1<=minutes<=5):
            raise ValueError("minutes must be an integer from 1 to 5")
        if start_seconds is not None and (minutes is not None or
                not math.isfinite(start_seconds) or not 1<=start_seconds<=359):
            raise ValueError("start_seconds must be 1–359, without minutes")
        if not math.isfinite(jump_before) or not .1<=jump_before<=60:
            raise ValueError("jump_before must be 0.1–60 seconds")
        low,high=jump_minutes
        if type(low) is not int or type(high) is not int or not 1<=low<=high<=5:
            raise ValueError("jump_minutes must be 1–5, MIN <= MAX")
        self.rng = rng or random.Random()
        self.jump_before = float(jump_before)
        self.jump_minutes = (low,high)
        duration = (start_seconds if start_seconds is not None else
                    self.rng.uniform(240,359.998) if minutes is None else
                    60*minutes+self.rng.randrange(13,54))
        self.deadline = now + duration
        self.jump_at = self.pick_jump(duration)
        self.jumps = 0

    def pick_jump(self, initial_duration=None):
        ceiling=self.jump_before if initial_duration is None else min(self.jump_before,initial_duration)
        # Keep the trigger strictly inside the selected window, even when
        # the user chooses a very short window or starts under the threshold.
        lower=min(1.05,ceiling*.5)
        upper=ceiling-min(.05,ceiling*.1)
        return self.rng.uniform(lower,upper)

    def remaining(self, now):
        remaining = self.deadline - now
        # A suspended terminal cannot display an overdue countdown.
        # Restore a positive value before the next frame, preserving seconds.
        if remaining <= 0:
            self.deadline += 60 * max(1, math.ceil((61 - remaining)/60))
            self.jump_at = self.pick_jump()
            self.jumps += 1
        elif remaining <= self.jump_at:
            # Normal jumps preserve the fractional seconds and occur only
            # inside the configured, strictly positive final window.
            self.deadline += 60*self.rng.randint(*self.jump_minutes)
            self.jump_at = self.pick_jump()
            self.jumps += 1
        return max(.001, self.deadline-now)

    def value(self, now):
        return max(1, math.ceil(self.remaining(now)))

def bitmap(text, scale):
    rows = []
    for y in range(5):
        line = '0'.join(FONT[c][y] for c in text)
        line = ''.join(('█' if c == '1' else ' ')*scale for c in line)
        rows.extend([line]*scale)
    return rows

def put(win,y,x,text,attrs=0):
    h,w=win.getmaxyx()
    if 0 <= y < h and x < w-1:
        try:win.addnstr(y,max(0,x),text[max(0,-x):],w-max(0,x)-1,attrs)
        except curses.error:pass

def center(win,y,text,attrs=0):
    _,w = win.getmaxyx()
    put(win,y,(w-len(text))//2,text,attrs)

SEGMENTS = {'0':'abcdef','1':'bc','2':'abdeg','3':'abcdg','4':'bcfg',
            '5':'acdfg','6':'acdefg','7':'abc','8':'abcdefg','9':'abcdfg'}

def segment_glyph(c):
    if c == ':': return ['  ','  ','██','  ','██','  ','  ']
    if c == '.': return [' ']*6+['█']
    seg=SEGMENTS[c]
    horizontal=lambda k: ' ███ ' if k in seg else '     '
    vertical=lambda left,right: ('█' if left in seg else ' ')+'   '+('█' if right in seg else ' ')
    return [horizontal('a'),vertical('f','b'),vertical('f','b'),horizontal('g'),
            vertical('e','c'),vertical('e','c'),horizontal('d')]

def digital(text,scale):
    glyphs=[segment_glyph(c) for c in text]
    rows=[]
    for y in range(7):
        row=' '.join(g[y] for g in glyphs)
        rows.extend([''.join(c*scale for c in row)]*scale)
    return rows

def flex_digit(c,w,h):
    if c in ':.' :
        width=max(1,w//3)
        rows=[' '*width for _ in range(h)]
        for y in ([h//3,2*h//3] if c==':' else [h-1]):
            rows[y]='█'*width
        return rows
    seg=SEGMENTS[c]
    t=max(1,min(w//4,h//10))
    mid=h//2
    rows=[]
    for y in range(h):
        horizontal = 'a' if y<t else 'd' if y>=h-t else 'g' if mid<=y<mid+t else None
        left,right=('f','b') if y<mid else ('e','c')
        row=[' ']*w
        if horizontal and horizontal in seg:
            inset=max(1,t//2) if w>=4 else 0
            for x in range(inset,w-inset): row[x]='█'
        else:
            if left in seg:
                for x in range(t):row[x]='█'
            if right in seg:
                for x in range(w-t,w):row[x]='█'
        rows.append(''.join(row))
    return rows

def flex_digital(text,w,h):
    glyphs=[flex_digit(c,w,h) for c in text]
    gap=' '*max(1,w//7)
    return [gap.join(g[y] for g in glyphs) for y in range(h)]

TITLE_SIZE=(764,49)
TITLE_PIXELS=zlib.decompress(base64.b85decode('c-rlqeRveb9mgk^yKn&$uTMz8U?lqZ_E-x7rUaq{4d`Qp=RtxRUjkJs5DF+Sr2$bX1&J@zMD#IgDwQS%5v;GsTaAjmi%3i{CMFU}s*RNQ&;&@Pm%`or_I7q}XZCk?Z_nRfcRM#T-}&xm_jYDyb_wxE&zo}d=N3#IKjxP`qR3An8@9ADzW?a_ne(RKH>#h@b~`L8yS#z2Xx;tFltEgpELfovWArm52A3jSyurdM%9ocu_r%=%ob(<fR4R<xs9U-}mg{G#_)F=Mg4`f5YI;A&u&FV(zV!DF)~20B8Br+hk<+cN@Ghd!uo6Qxjjy5VII(7CD(}Z@sZPw-&yX5ii*WJcg&qF5aF{a$Dh%7GTROwcP^SNEnCvms4yB4*gQoU+^02DP{e?Xd+GEuJ)F8X3sf$L#zBf=$_xFT$a`>~~8Q(pgf~-QoMojj-(Xyyph}iG8xQ&0n6(?JUeL7K|{mT!~2xQ;8{|e(VRfyP#%s!>HmxhG>f%`OTEU^yz_0h8ICp6N?WS`P~gYZ-c*@(_Q-Io#q_9vX8;lMt<N0$9JX~eQmPftKoA!H*y`*gPho&DK*^;wDi>L@w(vuFgfPw5OK6=F7qfPFd+oBc^NT-c|h<k(*q+3eHtI4ait-`Q_KW<Tq6_^`i2iv1q#p!4@$!I-R!?7SJv_qIn2`=^Frs1UR<6ztQhP}%o1DNFz2sd2+HvhFBY)oelb=`b1g$FlqtV9+-1_ScUaV1L0wfsu~MzOmv33Y+uvvQJtAY-@~1P$6jJC`EB#Fl7$hK1EYfACEUK9587sY{-MC>@QQ8^w+-r1jmrFwm|l!+Jnh{r40K^{l9!WAjN&}uAuCvVzk3-@q&f9Z>VV3{`ZztAz>qnZLBVjpfRvJ`YI;-eV|9jbCih}mA2Co)9t}zpAM2>pB2(yotT+zL-sp|;y-}4ow>ri3JDug*eCC>jqhW!{}wRl=(XyB|1T}Z{<{+F@9`7hK#~;(>=Vb6(6=)4DkN;gVSfbMxE+!G-te@~J9OQd)?%ObG01)q`@gRf?}*rdeL@xk+u9OMtEiLd&tb5i#5PtTvcDkMwG={oaM@oW&i+^akH3g0_M<=1?<ESVkgySleFvLixfzlDYB2FHAuQN$zf73@E&h)mL`M?)<Vpq&-C$aUgpKIzzm3O!ZvfR&Vrlk2^?fK6W*_uvHl;@r`vlCoY>PFkLc&HI_7mC0g?Q|PAzRwl+Uyst_wB?BMcID@{%=$*7#bTf?B5I;KG3WR2^(?P&t@A(;<3*Fp*6(f><{&QDi&pbXy9$moyEB+hGiYt7ZCTLvTv+-NejDzd-nNeRY=%~!~QD&wj*8e*#D3vF1I@SWV3G-L!u!2PTs8Zh8IV;49QZ(Bvkf|6)$VyPL}qRSrrmCqOkt}+x85>W51pyPP07w{$bulg6xw5{{B6<B-QThmw<T)rd5dBXqx@#UbnpybT~$e{U|W+Bg^valP`S#eCG?Y->p__l2>uOz1d&H(l(k_A#S4?_S;&$p&a7NCV1?}fr9&6pM8H*<_fY;2DEDJ<Hj^wvp<vS42=t`5Vp|_`|2a?K7z<T7(AkvSf71|@4V9-E66^%@tBsQCo=5J{;yfuE(8^#He#~>O(wx)KLr%s-TLgaJvmL3eR9nnEl&?5*qHqXS=v?%6@oV6vH$HXH$i3p0#JCbFknCCALqX8cLilXuBR`~UW+<s{h(oMnT^?>&(c0bQ6Xj{8vCc8?M-mm_khxW9tP}_hrlX4vFG!6!+rm@4z8~$_GP~qEX_btAz~xqHBZ|#T=rd{5re~l{jR=~POU?neQzZFs^Xu976}4bx1|R}5-R(~ikG!;gWjAKX%&WTMD6P?L}i~ev&7tRV4uwMeZ5nP{m!`jf%1PTP5sC$%EYR38lpkp^tZSw4B3dvKF!m}v_@;h=5Choh$`1EmiTm7u<tqQTUIR1e&>CS^ygcEr!7vqvfm%H@@8}u!EH3d{?y#uyjiQ@sOm9|tE#uOuH3;L;n}KO<pz&h%dk%hecwlzVBZ@(;29>_uIxVt8krah6+vt?!~R)G$?(A_tNEE$uwSHUjdH1b3*gqr$@9a4{iKuUzHc$dKIu}e*Uz^H`#(FulD-U$3Vj>Rvrk;>xvRA`j_?tRgvVLJ-Kt#IQN4M7R%D+ww8R|yWCE)>!=~(mQ65?tA{DweBCt;q!Jz6|Zl;IX52h;;R<eW})uXlGx#ORQ2m2TKo*mk1lKnKqsqNNee-!K}_6v~;T^ljjhesE$6^btHGDQMgWl1@=2P#0hW5a@d@@G~5KN$OixdV2fA9%Gb*}vfk@MxQP6%sb0u<xu7as#a|OK*bP!K%dLoL3{kg+2e~w#{ud_OEC+#6GyMJO9|jaq1uBu>un8$o^!-vnEHIS0P~|3j6THe~LH#zy-QB!@>5)*yc*!Fcmna=-*;g>5dsiR%0J5<1sj&XTJBiek||>R1Ws6yCe1+-;c`Kt*~f2f(i*6aoCRqSNw~4xxiz%K4T0gAJH4$CyI%F-mXO8ah<l^GS6iz;tpCHWuMZv*RtXGv#V71qyS{4^;AW)*$km#zq9I#2i!DyWplvv-+l%%25Y2*jX3PXRS1W8Zyw4AO?}<Bj5rxiyX(WNEL!pEu=?SO3%oZewIKVdn}3Gb?_BotMt<5^>w5pD4&<MwD~l7UW;29}eXW=$kujCazL<?j>?ebFqfF-HN`NoSYM63~leqi+{wUbChhJN!a$?ffiDz#Md$JbpWix=S#s2k@?Ef!*sI96Cn1z0o-PvCqg~`5vjY#a1GPb#v*Or%*N;+Bs+M+d#^GDS(gu1HQL(19j)?%M*GQqw&Dv8b6|EMcLXWy8OSnLk~_3$23l6q2C+Fq^M7S4^j`K-u(HY)prZO;ChSn^}AKRAT!!?PXt82g=`vi9pW>+^gbZtRoYi0m&Vwr0QM2^aY>*k4LQ$^K|i(>0uYj(2sW&C#jQvnAZvzXOl`^)a?)|Enz7gGP*fzKv+?I~rI5_eoOcRccCGqASe(a+tC2_*#VhobR=pR}o8W%zn*8CqZLh!bUXq$#gJadjXf>KMAk*Iu~QKUYLC_*NW_u`$gC%(YKVha9j6X9u5|kWdEBNhM2inQVSEe5s&?NFsQVMpLgWf9BCV_4sPIik2Z61HqVJ8mSo?xUxfY6dxOIZcbo~h65c$)O>D+~$C;Cd_E&$r@|kJFlg#{KXbBUv5s!WN=-7iA<5td`wQUM%hhH`Lyy)1m?<;d2D;pVu(VkGSPo@g8-x+ZO#}%%w{H(UAvF6j2f5_=hehQhevW;=skG{64rm^YU>W!~Vzs@O;vuoz;(v4O1O|?7Ly*TmO7`yDO{{myAgue'))

@functools.lru_cache(maxsize=16)
def large_title(width,rows):
    # Supersampled masks and half blocks preserve the typeface's contours.
    sw,sh=TITLE_SIZE
    ph=rows*2
    def lit(x,y):
        # Sample the destination pixel's center and two offsets for antialiasing.
        total=0
        for a,b in ((.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25)):
            sx=min(sw-1,int((x+a)*sw/width))
            sy=min(sh-1,int((y+b)*sh/ph))
            total+=TITLE_PIXELS[sy*sw+sx]
        return total>=510
    return [''.join((' ', '▄', '▀', '█')[2*lit(x,2*y)+lit(x,2*y+1)] for x in range(width)) for y in range(rows)]

def half_digital(text,w,h):
    # Two vertical samples per terminal row keep the small seven-segment digits
    # distinct even when the available fraction height is only three or four rows.
    raw=flex_digital(text,w,2*h)
    return [''.join((' ','▄','▀','█')[2*(a!=' ')+(b!=' ')] for a,b in zip(raw[y],raw[y+1]))
            for y in range(0,len(raw),2)]

def warning_size(clock_height):
    h=max(3,round(clock_height*.85))
    return max(7,round(h*1.8)),h

@functools.lru_cache(maxsize=16)
def warning_triangle(w,h,part='both'):
    # Outlined triangular caution signs, with an independently legible exclamation.
    ph=2*h
    mid=(w-1)/2
    thickness=max(1,round(h/5))
    pixels=[]
    for y in range(ph):
        radius=mid*y/(ph-1)
        left=round(mid-radius);right=round(mid+radius)
        row=[' ']*w
        if y>=ph-thickness:
            if part!='mark':row=['█']*w
        else:
            for x in range(w):
                if part!='mark' and left<=x<=right:row[x]='█'
            # Broad stem and separate square dot, fitted inside the outline.
            end=min(max(3,round(ph*.65)),ph-thickness-3)
            stem=max(1,round(ph*.20))<=y<end
            dot_start=max(end+1,min(ph-thickness-2,round(ph*.78)))
            dot=dot_start<=y<min(ph-thickness-1,dot_start+max(1,round(ph*.11)))
            if part!='outline' and (stem or dot):
                mark_width=max(1,round(w*.17))
                x0=round(mid-(mark_width-1)/2)
                for x in range(x0,x0+mark_width):
                    if left+1<=x<=right-1:row[x]='█' 
        pixels.append(''.join(row))
    return [''.join((' ','▄','▀','█')[2*(a!=' ')+(b!=' ')] for a,b in zip(pixels[y],pixels[y+1])) for y in range(0,ph,2)]

def layout(w,h,milliseconds):
    seconds,fraction=divmod(milliseconds,1000)
    time_text=f'{seconds//60:02d}:{seconds%60:02d}'
    frac=f'.{fraction:03d}'
    if w<52 or h<21:return ['SELF DESTRUCT IN:'],[time_text],[frac]
    main_h=max(5,min((h-6)//3,w//12))
    title=large_title(w-10,round(1.75*main_h))
    # Main clock is precisely half the heading's height, with half-size fractions.
    fraction_h=max(3,round(main_h/2))
    for dw in range(max(3,min(w//4,round(main_h*1.0))),2,-1):
        main=flex_digital(time_text,dw,main_h)
        minor=half_digital(frac,max(3,round(dw/2)),fraction_h)
        tw,_=warning_size(main_h)
        if len(main[0])+3+len(minor[0])+2*tw+6<=w-8:return title,main,minor
    return ['SELF DESTRUCT IN:'],[time_text],[frac]

def draw(win,milliseconds,warning,timer,border,triangle_attrs=None,mark_attr=None):
    left_warning,right_warning=triangle_attrs or (warning,warning)
    left_mark,right_mark=mark_attr if isinstance(mark_attr,tuple) else (mark_attr,mark_attr)
    h,w=win.getmaxyx()
    win.erase()
    if w<25 or h<8:
        sec,frac=divmod(milliseconds,1000)
        center(win,max(0,h//2-1),'SELF DESTRUCT IN:',warning)
        center(win,h//2,f'{sec//60:02d}:{sec%60:02d}.{frac:03d}',timer)
        win.refresh();return
    put(win,0,0,'┌'+'─'*(w-3)+'┐',border)
    put(win,h-1,0,'└'+'─'*(w-3)+'┘',border)
    for y in range(1,h-1):
        put(win,y,0,'│',border);put(win,y,w-2,'│',border)
    title,main,minor=layout(w,h,milliseconds)
    gap=2 if h>=21 else 1
    y=max(1,(h-len(title)-gap-len(main))//2)
    for row in title:
        center(win,y,row,warning);y+=1
    y+=gap
    blockw=len(main[0])+3+len(minor[0])
    if len(main)>1:
        tw,th=warning_size(len(main))
        tri=warning_triangle(tw,th,'outline')
        mark=warning_triangle(tw,th,'mark')
        groupw=blockw+2*tw+6
        left=(w-groupw)//2
        tri_y=y+(len(main)-th)//2
        for i,row in enumerate(tri):
            put(win,tri_y+i,left,row,left_warning)
            put(win,tri_y+i,left+tw+6+blockw,row,right_warning)
        # Only ink cells of the bright exclamation overlay the amber outline.
        for i,row in enumerate(mark):
            for j,c in enumerate(row):
                if c!=' ':
                    put(win,tri_y+i,left+j,c,left_mark if left_mark is not None else left_warning)
                    put(win,tri_y+i,left+tw+6+blockw+j,c,right_mark if right_mark is not None else right_warning)
        x=left+tw+3
    else:x=(w-blockw)//2
    for i,row in enumerate(main):put(win,y+i,x,row,timer)
    for i,row in enumerate(minor):
        put(win,y+len(main)-len(minor)+i,x+len(main[0])+3,row,timer)
    win.refresh()

def palette(win,color):
    if not curses.has_colors():return curses.A_BOLD,curses.A_BOLD,[curses.A_DIM,0,curses.A_BOLD],[curses.A_DIM,0,curses.A_BOLD],[curses.A_DIM,0,curses.A_BOLD],[curses.A_BOLD]*3
    curses.start_color()
    wide=curses.COLORS>=256
    bg=16 if wide else curses.COLOR_BLACK
    warning_color=196 if wide else curses.COLOR_RED
    timer_color=({'red':160,'amber':208,'green':46} if wide else
                 {'red':curses.COLOR_RED,'amber':curses.COLOR_YELLOW,'green':curses.COLOR_GREEN})[color]
    curses.init_pair(1,warning_color,bg);curses.init_pair(2,timer_color,bg);curses.init_pair(3,warning_color,bg)
    win.bkgd(' ',curses.color_pair(3))
    if wide and curses.COLOR_PAIRS>=9:
        for pair,col in enumerate((52,88,124,160,196),start=4):curses.init_pair(pair,col,bg)
        levels=[curses.color_pair(i) for i in range(4,9)]
    else:
        levels=[curses.color_pair(1)|curses.A_DIM,curses.color_pair(1),curses.color_pair(1)|curses.A_BOLD]
    timer=curses.color_pair(2)|curses.A_BOLD
    fades=[curses.color_pair(2)|curses.A_DIM,curses.color_pair(2),timer]
    if wide and curses.COLOR_PAIRS>=13:
        palette_colors={'red':(52,88,124,160),'amber':(94,130,172,208),'green':(22,28,34,46)}[color]
        for pair,col in enumerate(palette_colors,start=9):curses.init_pair(pair,col,bg)
        fades=[curses.color_pair(pair)|curses.A_BOLD for pair in range(9,13)]
    if wide and curses.COLOR_PAIRS>=19:
        for pair,col in enumerate((172,208,214),start=13):curses.init_pair(pair,col,bg)
        # Red foreground on the exact animated yellow body color.
        for pair,col in enumerate((172,208,214),start=16):curses.init_pair(pair,124,col)
        signs=[curses.color_pair(i)|curses.A_BOLD for i in (13,14,15)]
        mark=[curses.color_pair(i)|curses.A_BOLD for i in (16,17,18)]
    else:
        sign_pair=13 if curses.COLOR_PAIRS>=15 else 3
        mark_pair=14 if curses.COLOR_PAIRS>=15 else 4
        curses.init_pair(sign_pair,curses.COLOR_YELLOW,bg)
        curses.init_pair(mark_pair,curses.COLOR_RED,curses.COLOR_YELLOW)
        yellow=curses.color_pair(sign_pair)
        signs=[yellow|curses.A_DIM,yellow,yellow|curses.A_BOLD]
        mark=[curses.color_pair(mark_pair)|curses.A_BOLD]*3
    return curses.color_pair(1)|curses.A_BOLD,timer,levels,fades,signs,mark

class ClockFade:
    """Occasional, low-frequency brightness sag; no black frame or rapid flash."""
    def __init__(self,now,rng=None):
        self.rng=rng or random.Random()
        self.next=now+self.rng.uniform(.8,2.0)
        self.duration=.95

    def level(self,now,count):
        if now<self.next:return count-1
        progress=(now-self.next)/self.duration
        if progress>=1:
            self.next=now+self.rng.uniform(1.05,4.05)
            return count-1
        # A smooth single dip and return, leaving the digits legible.
        return max(0,min(count-1,round((count-1)*(1-.72*math.sin(math.pi*progress)**2))))

def alternating_levels(now,count):
    base=max(0,count-3)
    phase=(1+math.sin(math.tau*now/4.5))/2
    span=count-1-base
    return base+round(span*phase),base+round(span*(1-phase))

def run(win,minutes,color,alarm,reduced_motion,start_seconds=None,
        jump_before=DEFAULT_JUMP_BEFORE,jump_minutes=(1,3)):
    try:curses.curs_set(0)
    except curses.error:pass
    win.timeout(25)
    warning,timer,levels,fades,signs,mark=palette(win,color)
    fade=ClockFade(time.monotonic())
    countdown=Countdown(time.monotonic(),minutes,start_seconds=start_seconds,
                        jump_before=jump_before,jump_minutes=jump_minutes)
    last=None
    last_beep=0
    while True:
        now=time.monotonic()
        remaining=countdown.remaining(now)
        value=max(1,math.ceil(remaining*1000))
        urgency=max(0,min(1,(120-remaining)/90))
        # Slow, modest border pulse only; the main clock never flashes.
        pulse=0 if reduced_motion or remaining>=120 else (1+math.sin(now*math.tau/(2.8-1.0*urgency)))/2
        index=min(len(levels)-1,int((.07+urgency*.74+pulse*.20*urgency)*len(levels)))
        if remaining<12:index=len(levels)-1
        if alarm and remaining<120 and now-last_beep>max(.55,3-urgency*2.35):
            try:curses.beep()
            except curses.error:pass
            last_beep=now
        fade_index=len(fades)-1 if reduced_motion else fade.level(now,len(fades))
        left,right=alternating_levels(now,len(signs))
        triangle_attrs=(signs[-1],signs[-1]) if reduced_motion else (signs[left],signs[right])
        mark_attrs=(mark[-1],mark[-1]) if reduced_motion else (mark[left],mark[right])
        state=(value,win.getmaxyx(),index,fade_index,triangle_attrs)
        if state!=last:
            draw(win,value,warning,fades[fade_index],levels[index],triangle_attrs,mark_attrs);last=state
        try:key=win.getch()
        except curses.error:key=-1
        if key in (ord('q'),ord('Q'),27):break

def self_test():
    rng=random.Random(7342)
    c=Countdown(0,5,rng)
    prev=c.value(0)
    increases=0
    for sec in range(1,172801):
        value=c.value(sec)
        assert 0<value<360
        if value>prev:
            assert (value-prev+1)%60==0
            increases+=1
        prev=value
    assert increases>10
    assert 0<c.value(10**8)<360  # simulated machine sleep
    for s in range(0,100_000,997):
        text=f'{s//60:02d}:{s%60:02d}'
        assert len(bitmap(text,1))==5
    fine=Countdown(0,2,random.Random(11));last=fine.remaining(0)
    for i in range(1,24001):
        before = fine.deadline - i/40
        v=fine.remaining(i/40)
        assert 0<v<360
        if v>last:
            assert 0 < before < DEFAULT_JUMP_BEFORE and math.ceil(before*1000) < 5000
            assert abs((v-last+.025)/60-round((v-last+.025)/60))<1e-8
        last=v
    for seed in range(100):
        c = Countdown(0,5,random.Random(seed))
        for tick in range(1,86401):
            before = c.deadline-tick
            v = c.remaining(tick)
            assert 0 < v < 360
            if v > before:
                assert 0 < before < DEFAULT_JUMP_BEFORE
    for seed in range(1000):
        first=Countdown(0,rng=random.Random(seed))
        assert 240<=first.deadline<359.999
    assert len(digital('08:59',2)) == 14
    assert len(set(map(len,digital('08:59',2)))) == 1
    for w,h in [(40,12),(65,22),(80,24),(120,32),(180,48)]:
        title,main,minor=layout(w,h,119543)
        assert all('SIMULATION' not in row and 'EXIT' not in row for row in title+main+minor)
        assert max(map(len,title)) <= w and len(main[0])+len(minor[0])+2<=w
        if len(main)>1:
            assert abs(len(main)-2*len(minor))<=1
            assert abs(len(title)-1.75*len(main))<=.5
    # Exercise the exposed bounds and fixed or randomized minute increments.
    switches=0
    for window,amount,start in ((.1,(1,1),1),(1,(2,2),359),(5,(1,3),4),
                                (12,(2,4),90),(60,(5,5),180)):
        for seed in range(8):
            engine=Countdown(0,rng=random.Random(seed),start_seconds=start,
                             jump_before=window,jump_minutes=amount)
            assert engine.remaining(0)==start
            assert 0<engine.jump_at<min(window,start)
            for n in range(1,24001):
                tick=n/40
                prior=engine.deadline-tick
                v=engine.remaining(tick)
                assert 0<v<360
                if v>prior:
                    assert 0<prior<window
                    added=(v-prior)/60
                    assert abs(added-round(added))<1e-8 and amount[0]<=round(added)<=amount[1]
                    switches+=1
    assert switches>100
    for kwargs in (dict(minutes=0),dict(minutes=6),dict(minutes=2,start_seconds=10),
                   dict(start_seconds=0),dict(start_seconds=360),dict(start_seconds=float('nan')),
                   dict(jump_before=0),dict(jump_before=61),dict(jump_before=float('inf')),
                   dict(jump_minutes=(0,1)),dict(jump_minutes=(3,2)),dict(jump_minutes=(1,6))):
        try: Countdown(0,**kwargs)
        except ValueError: pass
        else: raise AssertionError(f"accepted invalid settings: {kwargs}")
    print(f'PASS: normal default jumps occur strictly inside the final five seconds; 48 simulated hours, {increases} whole-minute jumps; {switches} adjustable-window jumps; 40 Hz fractional clock; always positive and below six minutes.')

def main():
    p=argparse.ArgumentParser(description='Infinite pretend self-destruct timer. No destructive functionality.')
    p.add_argument('--version',action='version',version='HexLabs Self Destruct 1.4.0')
    starting=p.add_mutually_exclusive_group()
    starting.add_argument('--minutes',type=int,default=None,help='start within the selected minute (1–5; default randomized 4–6)')
    starting.add_argument('--start-seconds','--seconds',type=float,metavar='SECONDS',help='exact initial countdown (1–359 seconds)')
    p.add_argument('--jump-before',type=float,default=DEFAULT_JUMP_BEFORE,metavar='SECONDS',help='jump at a random positive time below this window (0.1–60; default 5)')
    p.add_argument('--jump-minutes',type=int,nargs=2,default=(1,3),metavar=('MIN','MAX'),help='randomized whole minutes added per jump (1–5; default 1 3)')
    p.add_argument('--color',choices=['red','amber','green'],default='red',help='countdown color')
    p.add_argument('--alarm',action='store_true',help='enable optional terminal bell')
    p.add_argument('--reduced-motion',action='store_true',help='disable the border pulse and clock brightness fades')
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    try:
        Countdown(0,a.minutes,random.Random(0),start_seconds=a.start_seconds,
                  jump_before=a.jump_before,jump_minutes=a.jump_minutes)
    except ValueError as error:
        p.error(str(error))
    if a.self_test:self_test();return
    try:curses.wrapper(run,a.minutes,a.color,a.alarm,a.reduced_motion,
                       a.start_seconds,a.jump_before,tuple(a.jump_minutes))
    except KeyboardInterrupt:pass
    except curses.error:print('Open this in a normal terminal (not an output-only console).')
if __name__=='__main__':main()
