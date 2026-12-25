#!/usr/bin/env python3
"""Genera gli oggetti della libreria in SVG (stessi disegni del file Figma)."""
from pathlib import Path
K,W,B,C,O,V,S='#1D1D1B','#EFEADC','#24427A','#9DB7C9','#D29A3A','#4F7A5A','#A4553A'
def r(x,y,w,h,f,rx=0,e=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" {e}/>'
def c(x,y,R,f,e=''): return f'<circle cx="{x}" cy="{y}" r="{R}" fill="{f}" {e}/>'
def p(d,f,e=''): return f'<path d="{d}" fill="{f}" {e}/>'
L=f'stroke="{K}" stroke-width="3"'
OGGETTI={
'robot':(208,212,[r(62,180,34,32,K),r(116,180,34,32,K),r(48,104,116,80,V,8),r(20,112,24,56,K,12),r(168,112,24,56,K,12),r(72,122,68,44,W,4),c(92,144,9,O),r(112,136,18,16,K),r(96,88,20,18,K),r(44,20,124,70,B,13),c(82,54,17,W),c(130,54,17,W),c(82,54,7,K),c(130,54,7,K),r(103,2,6,18,K),c(106,6,6,O)]),
'creatura':(73,100,[r(16,88,16,12,K,4),r(41,88,16,12,K,4),p('M14 90 C14 62 22 50 36.5 50 C51 50 59 62 59 90 Z',W,L),r(24,64,25,18,B,6),c(36.5,33,29,W,L),c(36.5,33,15,C),c(36.5,33,7,K),r(35,0,3,6,K),c(36.5,7,4,O)]),
'sfera':(135,180,[r(22,140,91,40,K,6),r(34,154,67,6,O),c(67.5,78,64,C,'fill-opacity="0.55" '+L),c(67.5,108,28,S),p('M40 104 Q67 118 95 104 L94 114 Q67 128 41 114 Z',O),r(65,56,5,26,K),p('M70 56 L96 64 L70 73 Z',W),p('M38 34 L42 46 L54 50 L42 54 L38 66 L34 54 L22 50 L34 46 Z',O),p('M96 26 Q116 40 120 64','none',f'stroke="{W}" stroke-width="6" stroke-linecap="round"')]),
'orso':(70,67,[c(19,11,10,S),c(51,11,10,S),c(14,58,9,S),c(56,58,9,S),r(16,34,38,33,S,16),c(35,23,21,S),c(35,30,9,W),c(35,27,3.5,K),c(27,19,2.5,K),c(43,19,2.5,K),r(26,41,18,7,K,2)]),
'clessidra':(101,144,[r(4,0,93,14,K,3),r(4,130,93,14,K,3),r(10,14,6,116,O),r(85,14,6,116,O),p('M24 14 H77 C77 44 56 62 54 72 C56 82 77 100 77 130 H24 C24 100 45 82 47 72 C45 62 24 44 24 14 Z',W,L),p('M35 42 H66 L51 66 Z',O),r(49,66,3,40,O),p('M27 128 L50.5 102 L74 128 Z',O)]),
'targa':(240,37,[p('M14 1 H238 L226 36 H2 Z',B,L),c(20,19,3,W),c(220,19,3,W),f'<text x="120" y="28" text-anchor="middle" font-family="Allerta Stencil" font-size="25" fill="{W}">FRENTANI</text>']),
'vinili':(215,178,[r(8,166,200,12,K,2),r(0,152,196,14,B,2),r(12,140,203,12,W,2,L),r(4,126,196,14,S,2),'<g transform="rotate(-5 108 66)">',r(48,6,120,120,K,3),c(108,66,46,V),c(108,66,17,W),c(108,66,4,K),r(48,104,120,8,O),'</g>']),
'scatola':(150,67,[r(6,18,138,49,B,3),r(0,6,150,18,B,3,L),r(64,18,22,18,O,2),c(75,28,4,K),r(14,48,36,6,W)]),
'diario':(150,156,['<g transform="rotate(-6 75 150)">',r(24,12,104,138,S,6),r(120,18,10,126,W,2),r(36,12,8,138,K),r(58,36,52,28,W,2),r(66,46,36,3,K),r(66,54,24,3,K),r(100,12,8,138,O),'</g>',r(10,148,132,8,K,2)]),
}
for nome,(w,h,parti) in OGGETTI.items():
    Path(__file__).with_name(nome+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{"".join(parti)}</svg>\n')
