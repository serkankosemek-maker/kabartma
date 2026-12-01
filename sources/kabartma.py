"""Kabartma ailesini üretir: python kabartma.py ../fonts  →  fonts/ttf ve fonts/woff2 (2 font)

Etiket makinesi fontu: plastik şeride harf harf bastırılan kabartma yazı. Harf iskeleti Modul'ün kalın iskeletidir
(glifler.py, genis.py, build_pro.embolden); harfler biraz daraltılır, köşeleri yuvarlatılır ve her harf ayrı basılmış
gibi hafifçe döner ve yukarı aşağı oynar. Her harfin ve rakamın 4 basılış biçimi vardır; calt yazarken bunları sırayla
değiştirir, yan yana iki aynı harf aynı durmaz.
  Kabartma        şeritsiz, yalnızca harfler
  Kabartma Serit  harfler şeridin içinden boşluk olarak oyulur; şerit rengi yazı rengidir, harfler zeminden görünür
Tek harf biçimlidir (etiket makineleri büyük harf basar): küçük harfler büyük harflerin biçimini kullanır. Türkçe metinde
(locl, TRK) i, noktalı İ olur. Biçimler Shapely ile çizilir; sürümü requirements.txt'de sabittir. Basılış oynamaları sabit
tohumla üretilir; her derleme bayt bayt aynı fontu verir. İç adlar ASCII'dir (Google Fonts kuralı)."""
import os, sys, random, unicodedata
from shapely.geometry import box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram
from build import PX
from genis import full_set, compose, MARKS
import build_pro as bp

FAMILY = 'Kabartma'   # proje adı (telif satırı)
VERSION = '1.000'
REPO = 'https://github.com/serkankosemek-maker/kabartma'
UPM = 2048
LINE_ASC, LINE_DESC = 1920, -640   # satır aralığı 1,25 em (Google Fonts en az 1,2 ister)
BAND = (-330, 1800)                # şerit: alt ve üst kenar
SQ = 0.84                          # yatay daraltma
NALT = 4
DESC = 'Kabartma: embossed label-maker lettering, pressed one character at a time. Kabartma Serit punches the letters out of the tape.'
STYLES = [('Kabartma', False), ('Kabartma Serit', True)]
LOWER_MAP = {'ß': 'ẞ', 'ı': 'I', 'ĸ': 'K', 'ȷ': 'J'}


def skeleton():
    """Modul'ün kalın (iki piksellik) iskeleti."""
    G, _ = full_set()
    BG = {}
    for ch, tr in G.items():
        dec = unicodedata.decomposition(ch)
        if ch not in bp.BOLD_OVR and len(dec.split()) == 2 and not dec.startswith('<'): continue
        BG[ch] = bp.BOLD_OVR.get(ch) or bp.embolden(*tr)[0]
    for ch in G:
        if ch not in BG:
            r = compose(ch, BG, bp.bold_acc)
            BG[ch] = r if r else bp.embolden(*G[ch])[0]
    return {ch: BG[ch] for ch in G}


def letter_geom(top, rows):
    sq = []
    for j, r in enumerate(rows):
        y = top - j - 1
        for i, c in enumerate(r):
            if c == '#': sq.append(box(i * PX * SQ, y * PX, (i + 1) * PX * SQ, (y + 1) * PX))
    if not sq: return None, len(rows[0]) * PX * SQ
    g = unary_union(sq).buffer(1, join_style='mitre').buffer(-1, join_style='mitre')
    g = g.buffer(-34, join_style='round').buffer(34, join_style='round')   # dış köşeler yuvarlak
    g = g.buffer(22, join_style='round').buffer(-22, join_style='round')   # iç köşeler yuvarlak
    return g, len(rows[0]) * PX * SQ


def press(g, seed):
    """Her harf ayrı basılır: biraz döner, biraz yukarı aşağı oynar."""
    rng = random.Random(seed)
    if g is None: return g
    c = g.centroid
    g = affinity.rotate(g, rng.uniform(-2.2, 2.2), origin=(c.x, 600))
    return affinity.translate(g, 0, rng.uniform(-38, 38))


def to_glyph(geom):
    pen = TTGlyphPen(None)
    if geom is None or geom.is_empty: return pen.glyph()
    for poly in getattr(geom, 'geoms', [geom]):
        if poly.is_empty: continue
        poly = orient(poly.simplify(1.5), sign=-1.0)
        for ring in [poly.exterior] + list(poly.interiors):
            c = [(round(x), round(y)) for x, y in ring.coords][:-1]
            c = [q for k, q in enumerate(c) if q != c[k - 1]]
            if len(c) < 3: continue
            pen.moveTo(c[0]); [pen.lineTo(q) for q in c[1:]]; pen.closePath()
    return pen.glyph()


def build(family, band, path):
    G = skeleton()
    order = ['.notdef', 'space']; cmap = {32: 'space', 0xA0: 'space'}; glyphs = {}; adv = {}
    sp_w = int(5 * PX * SQ)
    glyphs['.notdef'] = to_glyph(box(80, 0, 800, 1280).difference(box(180, 100, 700, 1180))); adv['.notdef'] = 900
    glyphs['space'] = to_glyph(None); adv['space'] = sp_w
    if band:   # şeritte boşluk da bir şerit parçasıdır; boşluk karakteri boş kalır, rlig onu şerit parçasıyla değiştirir
        glyphs['space.tape'] = to_glyph(box(-8, BAND[0], sp_w + 8, BAND[1])); adv['space.tape'] = sp_w; order.append('space.tape')
    names = {}; alts = []; anchors = {}

    def add(name, geom, w):
        gap = int(1.6 * PX * SQ); W = int(w + gap)
        if geom is not None: geom = affinity.translate(geom, gap / 2, 0)
        if band:   # şerit: harf, şeridin içinden oyulur
            b = box(-8, BAND[0], W + 8, BAND[1]); geom = b if geom is None else b.difference(geom)
        glyphs[name] = to_glyph(geom); order.append(name); adv[name] = W

    for ch, (top, rows) in G.items():
        if ch in MARKS: continue
        if ch.islower() and ((ch.upper() != ch and ch.upper() in G and len(ch.upper()) == 1) or ch in LOWER_MAP): continue
        name = bp.gname(ch); names[ch] = name; cmap[ord(ch)] = name
        if ch == '-': cmap[0x2010] = name; cmap[0x2011] = name
        base, w = letter_geom(top, rows)
        add(name, press(base, f'{ch}-0'), w)
        if ch.isalpha(): anchors[name] = (int(0.8 * PX * SQ + w / 2), (top + 1) * PX)
        if ch.isalnum():
            alts.append(name)
            for i in range(1, NALT): add(f'{name}.a{i}', press(base, f'{ch}-{i}'), w)
    for ch in G:                                    # küçük harfler büyük harf biçimini kullanır
        if ord(ch) in cmap or ch in MARKS: continue
        up = LOWER_MAP.get(ch) or (ch.upper() if len(ch.upper()) == 1 else None)
        if up and up in names: cmap[ord(ch)] = names[up]
    # Türkçe i: ayrı glif (I biçimi); locl TRK ile İ olur
    top, rows = G['I']; base, w = letter_geom(top, rows); add('i.uc', press(base, 'I-0'), w); cmap[ord('i')] = 'i.uc'
    marks = []
    for ch, (top, rows) in MARKS.items():
        g, w = letter_geom(top, rows); n = bp.gname(ch)
        glyphs[n] = to_glyph(g); order.append(n); adv[n] = 0; cmap[ord(ch)] = n; marks.append((n, ord(ch), top, len(rows), w))

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
    glyf = fb.font['glyf']; hm = {}
    for n in order:
        g = glyf[n]; g.recalcBounds(glyf); hm[n] = (adv[n], g.xMin if g.numberOfContours else 0)
    fb.setupHorizontalMetrics(hm)
    gl = [glyf[n] for n in order if glyf[n].numberOfContours]
    ymax, ymin = max(g.yMax for g in gl), min(g.yMin for g in gl)
    assert ymax <= LINE_ASC and ymin >= LINE_DESC, (ymax, ymin)
    fb.setupHorizontalHeader(ascent=LINE_ASC, descent=LINE_DESC, lineGap=0)
    ps = family.replace(' ', '') + '-Regular'
    fb.setupNameTable({'copyright': f'Copyright 2026 The {FAMILY} Project Authors ({REPO})',
                       'familyName': family, 'styleName': 'Regular', 'uniqueFontIdentifier': f'{VERSION};BKYP;{ps}',
                       'fullName': f'{family} Regular', 'version': f'Version {VERSION}', 'psName': ps,
                       'manufacturer': 'barkodyap.com', 'designer': 'Serkan KÖSEMEK', 'description': DESC,
                       'vendorURL': REPO, 'designerURL': 'https://barkodyap.com',
                       'licenseDescription': 'This Font Software is licensed under the SIL Open Font License, Version 1.1. '
                                             'This license is available with a FAQ at: https://openfontlicense.org',
                       'licenseInfoURL': 'https://openfontlicense.org'}, mac=False)
    fb.setupOS2(version=4, usWeightClass=400, usWidthClass=4, fsType=0, achVendID='BKYP', fsSelection=0x40 | 0x80,
                sTypoAscender=LINE_ASC, sTypoDescender=LINE_DESC, sTypoLineGap=0,
                usWinAscent=max(LINE_ASC, ymax), usWinDescent=max(-LINE_DESC, -ymin),
                sxHeight=1280, sCapHeight=1280, usDefaultChar=0, usBreakChar=32,
                panose={'bFamilyType': 2, 'bSerifStyle': 11, 'bWeight': 7, 'bProportion': 6, 'bContrast': 2, 'bStrokeVariation': 2,
                        'bArmStyle': 3, 'bLetterForm': 2, 'bMidline': 2, 'bXHeight': 4})
    fb.setupPost(isFixedPitch=0, underlinePosition=-2 * PX, underlineThickness=PX)
    fb.setupHead(unitsPerEm=UPM, fontRevision=float(VERSION))
    prep = newTable('prep'); prep.program = ttProgram.Program()
    prep.program.fromAssembly(['PUSHW[ ]', '511', 'SCANCTRL[ ]', 'PUSHB[ ]', '4', 'SCANTYPE[ ]']); fb.font['prep'] = prep
    gasp = newTable('gasp'); gasp.version = 1; gasp.gaspRange = {0xFFFF: 0x000F}; fb.font['gasp'] = gasp

    A = [' '.join(f'{n}.a{i}' for n in alts) for i in range(1, NALT)]
    fea = ("languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nlanguagesystem latn TRK;\n"
           f"feature locl {{ script latn; language TRK; sub i.uc by {names['İ']}; }} locl;\n"
           f"@D = [{' '.join(alts)}];\n" + ''.join(f"@A{i} = [{A[i - 1]}];\n" for i in range(1, NALT)) +
           "feature calt {\n  sub @D @D' by @A1;\n  sub @A1 @D' by @A2;\n  sub @A2 @D' by @A3;\n} calt;\n")
    if band: fea += "feature rlig { sub space by space.tape; } rlig;\n"
    mark_names = [m[0] for m in marks]
    TOP = [m for m in marks if m[1] not in (0x326, 0x327, 0x328)]
    fea += (f"table GDEF {{ GlyphClassDef [{' '.join(n for n in order if n not in mark_names and n != '.notdef')}], , "
            f"[{' '.join(mark_names)}], ; }} GDEF;\n")
    for (n, cp, top, nr, w) in marks:
        if (n, cp, top, nr, w) in TOP: fea += f"markClass {n} <anchor {int(w / 2)} {(top - nr) * PX}> @TOP;\n"
        else: fea += f"markClass {n} <anchor {int(w / 2)} {top * PX}> @BOT;\n"
    allb = dict(anchors)
    for n, a in anchors.items():
        for i in range(1, NALT): allb[f'{n}.a{i}'] = a
    allb['i.uc'] = anchors.get(names['I'], (300, 1408))
    fea += "feature mark {\n" + ''.join(f"  pos base {n} <anchor {ax} {ay}> mark @TOP <anchor {ax} 0> mark @BOT;\n"
                                        for n, (ax, ay) in allb.items() if n in glyphs) + "} mark;\n"
    fea += "feature mkmk {\n" + ''.join(f"  pos mark {n} <anchor {int(w / 2)} {(top + 1) * PX}> mark @TOP;\n"
                                        for (n, cp, top, nr, w) in TOP) + "} mkmk;\n"
    addOpenTypeFeaturesFromString(fb.font, fea)
    os2 = fb.font['OS/2']; os2.recalcUnicodeRanges(fb.font); os2.recalcCodePageRanges(fb.font)
    os2.usFirstCharIndex = min(cmap); os2.usLastCharIndex = min(max(cmap), 0xFFFF)
    fb.font['head'].created = fb.font['head'].modified = 0x0000_0000_E3C2_5A80
    fb.save(path)
    f = TTFont(path, recalcTimestamp=False); f.flavor = 'woff2'; f.save(path.replace('/ttf/', '/woff2/').replace('.ttf', '.woff2'))
    return len(order)


if __name__ == '__main__':
    # feaLib tabloları kümelerin sırasına göre yerleştirir; sabit hash tohumu her derlemede bayt bayt aynı dosyayı verir
    if os.environ.get('PYTHONHASHSEED') != '0':
        os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)
    out = sys.argv[1] if len(sys.argv) > 1 else '../fonts'
    os.makedirs(out + '/ttf', exist_ok=True); os.makedirs(out + '/woff2', exist_ok=True)
    for family, band in STYLES:
        ps = family.replace(' ', '') + '-Regular'
        print(ps, build(family, band, f'{out}/ttf/{ps}.ttf'), 'glif')
