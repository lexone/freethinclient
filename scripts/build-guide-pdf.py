#!/usr/bin/env python3
"""Render the illustrated Markdown guide as a standalone PDF."""
import html
import os
import re
import sys
import tempfile
from pathlib import Path

if os.name=='nt':sys.path.insert(0,str(Path(tempfile.gettempdir())/'ftc-docdeps'))
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Image,Spacer,PageBreak,Preformatted,Table,TableStyle,KeepTogether

ROOT=Path(__file__).resolve().parents[1]


def main():
    fonts=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    if fonts.exists():normal,bold,mono=fonts/'arial.ttf',fonts/'arialbd.ttf',fonts/'consola.ttf'
    else:
        fonts=Path('/usr/share/fonts/truetype/dejavu');normal,bold,mono=fonts/'DejaVuSans.ttf',fonts/'DejaVuSans-Bold.ttf',fonts/'DejaVuSansMono.ttf'
    for name,file in [('FTCSans',normal),('FTCBold',bold),('FTCMono',mono)]:pdfmetrics.registerFont(TTFont(name,str(file)))
    pdfmetrics.registerFontFamily('FTCSans',normal='FTCSans',bold='FTCBold')
    navy=colors.HexColor('#0a2341');blue=colors.HexColor('#1565dd');muted=colors.HexColor('#526a85')
    body=ParagraphStyle('Body',fontName='FTCSans',fontSize=10.3,leading=14.5,textColor=navy,spaceAfter=8)
    title=ParagraphStyle('Title',parent=body,fontName='FTCBold',fontSize=25,leading=30,spaceAfter=18)
    heading=ParagraphStyle('Heading',parent=body,fontName='FTCBold',fontSize=17,leading=22,spaceAfter=13)
    caption=ParagraphStyle('Caption',parent=body,fontSize=8.7,leading=12,textColor=muted,spaceAfter=10)
    code=ParagraphStyle('Code',fontName='FTCMono',fontSize=8.0,leading=11,backColor=colors.HexColor('#eff4fb'),borderPadding=9,spaceBefore=5,spaceAfter=13)
    output=ROOT/'docs/FreeThinClient-Instalacao.pdf'
    doc=SimpleDocTemplate(str(output),pagesize=A4,rightMargin=35,leftMargin=35,topMargin=53,bottomMargin=43,title='FreeThinClient - Instalação e operação',author='Everton S Oliveira')
    width=A4[0]-70;story=[]
    def inline(text):
        text=html.escape(text.replace('\u2011','-').replace('—','-').replace('–','-'))
        text=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',text)
        text=re.sub(r'`([^`]+)`',r'<font name="FTCMono" size="9">\1</font>',text)
        text=re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'\1',text)
        return text
    lines=(ROOT/'docs/INSTALACAO.md').read_text(encoding='utf-8').splitlines();paragraph=[];i=0
    def flush():
        if paragraph:story.append(Paragraph(inline(' '.join(paragraph)),body));paragraph.clear()
    while i<len(lines):
        line=lines[i]
        if line.startswith('```'):
            flush();block=[];i+=1
            while i<len(lines) and not lines[i].startswith('```'):block.append(lines[i]);i+=1
            story.append(Preformatted('\n'.join(block),code))
        elif line.startswith('## '):
            flush();story.append(PageBreak());story.append(Paragraph(inline(line[3:]),heading))
        elif line.startswith('# '):
            flush();story.append(Paragraph('GUIA ILUSTRADO · 0.2.7',caption));story.append(Paragraph(inline(line[2:]),title))
        elif line.startswith('!['):
            flush();match=re.match(r'!\[([^]]+)\]\(([^)]+)\)',line)
            if match:
                path=ROOT/'docs'/match[2];image=Image(str(path));factor=min(width/image.imageWidth,390/image.imageHeight)
                image.drawWidth=image.imageWidth*factor;image.drawHeight=image.imageHeight*factor
                story.append(KeepTogether([Spacer(1,7),image,Spacer(1,7),Paragraph(inline(match[1])+' - ambiente de demonstração.',caption)]))
        elif line.startswith('|'):
            flush();rows=[]
            while i<len(lines) and lines[i].startswith('|'):
                row=[cell.strip() for cell in lines[i].strip('|').split('|')]
                if not all(re.fullmatch('[-: ]+',cell or '-') for cell in row):rows.append([Paragraph(inline(cell),caption) for cell in row])
                i+=1
            table=Table(rows,colWidths=[width/len(rows[0])]*len(rows[0]),repeatRows=1)
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7effb')),('BOX',(0,0),(-1,-1),.6,colors.HexColor('#c8d7e9')),('INNERGRID',(0,0),(-1,-1),.4,colors.HexColor('#dce5f0')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),8)]))
            story.extend([table,Spacer(1,10)]);continue
        elif not line.strip():flush()
        else:paragraph.append(line)
        i+=1
    flush()
    def decorate(canvas,document):
        canvas.setFillColor(navy);canvas.rect(0,A4[1]-31,A4[0],31,fill=1,stroke=0)
        canvas.setFillColor(colors.white);canvas.setFont('FTCBold',9);canvas.drawString(35,A4[1]-20,'FreeThinClient | instalação e operação')
        canvas.setFont('FTCSans',8);canvas.setFillColor(muted);canvas.drawString(35,25,'Everton S Oliveira · Versão 0.2.7 · Capturas de demonstração')
        canvas.drawRightString(A4[0]-35,25,str(document.page))
    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
    print(output)


if __name__=='__main__':main()
