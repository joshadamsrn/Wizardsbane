#!/usr/bin/env python3
"""Convert the author's downloaded Word manuscript into a portable web/EPUB edition.

Never uploads the source, comments, revision identities, or reference notes.
Pass the final story paragraph explicitly after reviewing the source boundary.
"""
from pathlib import Path
import argparse, hashlib, html, io, json, re, shutil, zipfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps

NS = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
W='{'+NS['w']+'}'
def val(e, default=None): return e.get(W+'val',default) if e is not None else default
def text(p): return ''.join(n.text or '' for n in p.iter(W+'t')).strip()
def enabled(props, key): return val(props.find('w:'+key,NS),'1') not in ['0','false','off'] if props is not None and props.find('w:'+key,NS) is not None else False
def runs_html(p):
    chunks=[]
    for r in p.iter(W+'r'):
        value=''.join(html.escape(n.text or '') if n.tag==W+'t' else '<br />' if n.tag==W+'br' and val_type(n)!='page' else ' ' if n.tag==W+'tab' else '' for n in r)
        if not value: continue
        props=r.find('w:rPr',NS)
        for prop,tag in [('i','em'),('b','strong'),('strike','s')]:
            if enabled(props,prop): value=f'<{tag}>{value}</{tag}>'
        chunks.append(value)
    return ''.join(chunks).strip()
def val_type(n): return n.get(W+'type','textWrapping')
def xhtml(title,body):
    return f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en"><head><title>{html.escape(title)}</title><meta charset="utf-8"/><link rel="stylesheet" href="book.css"/></head><body>{body}</body></html>'
EPUB_CSS='''body{font-family:Georgia,serif;line-height:1.65;margin:5%;color:#20251f}h1,h2{text-align:center;line-height:1.2;font-weight:normal}h1{font-size:1.8em;margin:2em 0 .6em}h2{font-size:1.3em;margin:0 0 2em}p{margin:0;text-indent:1.3em;orphans:2;widows:2}p:first-of-type{ text-indent:0}p.scene-break{text-align:center;text-indent:0;margin:1.8em 0}figure{margin:2em auto;page-break-inside:avoid;text-align:center}img{max-width:100%;max-height:85vh;height:auto}nav li{margin:.7em 0}.cover{text-align:center}.cover img{height:auto;max-height:90vh}.byline{text-align:center;text-indent:0;margin:1.5em 0}'''

def title_supplements(path,source_hash):
    if path is None: return {}
    data=json.loads(path.read_text())
    if data.get('sourceSha256')!=source_hash: raise ValueError('Chapter titles belong to a different manuscript; review the mapping before rebuilding')
    titles=data.get('titles')
    if not isinstance(titles,dict) or any(not re.fullmatch(r'chapter-\d{2}',key) or not isinstance(value,str) or not value.strip() or len(value)>80 for key,value in titles.items()):
        raise ValueError('Invalid chapter title supplement')
    return titles.copy()

def build(source,out,source_date,story_end,chapter_titles=None,cover_path=None):
    edition_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    supplements=title_supplements(chapter_titles,edition_hash)
    cover_bytes=cover_path.read_bytes() if cover_path else None
    out.mkdir(parents=True,exist_ok=True);assets=out/'images'
    if assets.exists(): shutil.rmtree(assets)
    assets.mkdir()
    images=[]
    if cover_bytes:
        im=Image.open(io.BytesIO(cover_bytes));im.load()
        if im.format!='JPEG': raise ValueError('The supplied cover must be a JPEG')
        (assets/'cover.jpg').write_bytes(cover_bytes)
        images.append({'file':'images/cover.jpg','width':im.width,'height':im.height})
    with zipfile.ZipFile(source) as z:
        root=ET.fromstring(z.read('word/document.xml'));paragraphs=root.findall('w:body/w:p',NS)
        if root.findall('.//w:tbl',NS) or root.findall('.//w:txbxContent',NS): raise ValueError('Review table or text-box content before conversion')
        headings=[i for i,p in enumerate(paragraphs) if val(p.find('w:pPr/w:pStyle',NS))=='Title' and re.fullmatch(r'Prologue|Epilogue|Chapter [IVXLCDM]+',text(p))]
        assert text(paragraphs[headings[0]])=='Prologue' and text(paragraphs[headings[-1]])=='Epilogue'
        assert story_end>headings[-1] and story_end<len(paragraphs)
        rels={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('word/_rels/document.xml.rels'))}
        image_names={}
        for p in paragraphs[:story_end+1]:
            for b in p.findall('.//a:blip',NS):
                rid=b.get('{'+NS['r']+'}embed');target=rels.get(rid,'')
                if not target.startswith('media/'): raise ValueError('Unexpected drawing source')
                if rid in image_names: continue
                name='cover.jpg' if not images else f'illustration-{len(images):02d}.jpg'
                im=ImageOps.exif_transpose(Image.open(io.BytesIO(z.read('word/'+target)))).convert('RGB');im.thumbnail((1200,1600));im.save(assets/name,quality=86,optimize=True,progressive=True)
                image_names[rid]=name;images.append({'file':'images/'+name,'width':im.width,'height':im.height})
        chapters=[];kept=[];removed_rules=[]
        for position,start in enumerate(headings):
            end=headings[position+1] if position+1<len(headings) else story_end+1
            label=text(paragraphs[start]);slug='prologue' if position==0 else 'epilogue' if position==len(headings)-1 else f'chapter-{position:02d}'
            subtitle='';blocks=[];plain=[];body_started=False;restored_title=supplements.pop(slug,'')
            kept.append(start)
            for i in range(start+1,end):
                p=paragraphs[i];t=text(p)
                if t and re.fullmatch(r'[_─━—-]{5,}',t): removed_rules.append(i);continue
                if t and not body_started and len(t)<80 and val(p.find('w:pPr/w:jc',NS))=='center' and not re.fullmatch(r'[.·…*\s]+',t) and (not restored_title or t==restored_title):
                    subtitle=t;kept.append(i);continue
                if t:
                    body_started=True;kept.append(i);plain.append(t)
                    scene=bool(re.fullmatch(r'[.·…*\s]+',t))
                    # Repeated source ellipses are one visual scene divider, with the text retained.
                    if scene and blocks and blocks[-1]['kind']=='scene':
                        blocks[-1]['html']+= '<br />'+runs_html(p);blocks[-1]['text']+='\n'+t
                    else: blocks.append({'kind':'scene' if scene else 'paragraph','id':f'p-{i}','html':runs_html(p),'text':t})
                for b in p.findall('.//a:blip',NS):
                    name=image_names[b.get('{'+NS['r']+'}embed')];info=next(x for x in images if x['file']=='images/'+name)
                    blocks.append({'kind':'image','id':f'image-{i}','src':info['file'],'width':info['width'],'height':info['height'],'alt':f'Illustration from {label}'})
            assert blocks and plain, f'Empty chapter {label}'
            if subtitle and restored_title and subtitle!=restored_title: raise ValueError(f'Supplement conflicts with manuscript title for {label}')
            subtitle=subtitle or restored_title
            chapters.append({'id':slug,'label':label,'subtitle':subtitle,'title':label+(' — '+subtitle if subtitle else ''),'words':sum(len(p.split()) for p in plain),'blocks':blocks})
        if supplements: raise ValueError('Chapter title supplement contains unknown chapters')
        book={'id':'wizards-bane-'+edition_hash[:12],'title':'Wizard’s Bane','author':'J Adams','sourceDate':source_date,'cover':images[0] if images else None,'chapters':chapters,'words':sum(c['words'] for c in chapters)}
        (out/'book.json').write_text(json.dumps(book,ensure_ascii=False,separators=(',',':')))
        plain='WIZARD’S BANE\nby J Adams\n\n'+ '\n\n'.join(c['label']+('\n'+c['subtitle'] if c['subtitle'] else '')+'\n\n'+'\n\n'.join(b['text'] for b in c['blocks'] if 'text' in b) for c in chapters)+'\n'
        (out/'wizards-bane.txt').write_text(plain)
        # The EPUB spine has one XHTML document per chapter, not multiple chapters in one print-layout page.
        with zipfile.ZipFile(out/'wizards-bane.epub','w',compression=zipfile.ZIP_DEFLATED) as epub:
            epub.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
            epub.writestr('META-INF/container.xml','<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
            epub.writestr('EPUB/book.css',EPUB_CSS)
            cover_art='<img src="images/cover.jpg" alt="Wizard’s Bane book cover"/>' if images else ''
            epub.writestr('EPUB/cover.xhtml',xhtml('Wizard’s Bane',f'<section class="cover">{cover_art}<h1>Wizard’s Bane</h1><p class="byline">A novel by J Adams</p></section>'))
            for im in images: epub.write(out/im['file'],'EPUB/'+im['file'])
            for c in chapters:
                body=f'<h1>{html.escape(c["label"])}</h1>'+ (f'<h2>{html.escape(c["subtitle"])}</h2>' if c['subtitle'] else '')
                for b in c['blocks']:
                    if b['kind']=='image': body+=f'<figure><img src="{b["src"]}" alt="{html.escape(b["alt"])}" width="{b["width"]}" height="{b["height"]}"/></figure>'
                    else: body+=f'<p id="{b["id"]}"'+(' class="scene-break"' if b['kind']=='scene' else '')+'>'+b['html']+'</p>'
                epub.writestr('EPUB/'+c['id']+'.xhtml',xhtml(c['title'],body))
            toc=''.join(f'<li><a href="{c["id"]}.xhtml">{html.escape(c["title"])}</a></li>' for c in chapters)
            epub.writestr('EPUB/nav.xhtml',xhtml('Contents',f'<nav epub:type="toc" id="toc"><h1>Contents</h1><ol><li><a href="cover.xhtml">Cover</a></li>{toc}</ol></nav>'))
            navpoints=''.join(f'<navPoint id="n{i+1}" playOrder="{i+1}"><navLabel><text>{html.escape(c["title"])}</text></navLabel><content src="{c["id"]}.xhtml"/></navPoint>' for i,c in enumerate(chapters))
            epub.writestr('EPUB/toc.ncx',f'<?xml version="1.0"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="urn:sha256:{edition_hash}"/><meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head><docTitle><text>Wizard’s Bane</text></docTitle><navMap>{navpoints}</navMap></ncx>')
            manifest='<item id="style" href="book.css" media-type="text/css"/><item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
            manifest+=''.join(f'<item id="img{i}" href="{im["file"]}" media-type="image/jpeg"'+(' properties="cover-image"' if i==0 else '')+'/>' for i,im in enumerate(images))
            manifest+=''.join(f'<item id="{c["id"]}" href="{c["id"]}.xhtml" media-type="application/xhtml+xml"/>' for c in chapters)
            spine='<itemref idref="cover"/>'+''.join(f'<itemref idref="{c["id"]}"/>' for c in chapters)
            cover_meta='<meta name="cover" content="img0"/>' if images else ''
            epub.writestr('EPUB/package.opf',f'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="en"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="book-id">urn:sha256:{edition_hash}</dc:identifier><dc:title>Wizard’s Bane</dc:title><dc:creator>J Adams</dc:creator><dc:language>en</dc:language><meta property="dcterms:modified">{source_date}T00:00:00Z</meta>{cover_meta}</metadata><manifest>{manifest}</manifest><spine toc="ncx">{spine}</spine></package>')
        expected=[i for i in range(headings[0],story_end+1) if text(paragraphs[i]) and i not in removed_rules]
        assert sorted(kept)==expected,'A nonempty story paragraph was lost or duplicated'
        report={'sourceSha256':edition_hash,'sourceDate':source_date,'sourceBytes':source.stat().st_size,'chapters':len(chapters),'numberedChapters':len(chapters)-2,'words':book['words'],'retainedTextParagraphs':len(kept),'images':len(images),'omittedPrintRules':removed_rules,'storyStartParagraph':headings[0],'storyEndParagraph':story_end,'nonStoryTrailingParagraphs':[i for i in range(story_end+1,len(paragraphs)) if text(paragraphs[i])],'commentsExcluded':True,'trackedInsertionsIncludedAsVisible':len(root.findall('.//w:ins',NS)),'epubBytes':(out/'wizards-bane.epub').stat().st_size}
        return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--date',required=True);p.add_argument('--story-end',required=True,type=int);p.add_argument('--report',required=True,type=Path);p.add_argument('--chapter-titles',type=Path);p.add_argument('--cover',type=Path);a=p.parse_args();report=build(a.source,a.output,a.date,a.story_end,a.chapter_titles,a.cover);a.report.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
