"""Immagini per Instagram e X (1080x1350, formato 4:5 del feed) generate in automatico.
Solo grafica del sito: testo, colori e logo rAKings. Nessuna immagine ufficiale Pokemon."""
import os
from PIL import Image, ImageDraw, ImageFont

QUI = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(QUI, "bric.ttf")   # carattere del sito (Bricolage Grotesque, licenza libera OFL)
W, H = 1080, 1350
BG, CARD, LINE = (20, 18, 10), (33, 29, 12), (70, 62, 30)
GIALLO, INK, BIANCO, GRIGIO = (255, 210, 31), (74, 54, 0), (245, 243, 235), (170, 165, 150)
ORO, ARGENTO, BRONZO = (255, 210, 31), (205, 210, 220), (214, 150, 90)


def f(size, peso="Bold"):
    ft = ImageFont.truetype(FONT, size)
    try:
        ft.set_variation_by_name(peso)
    except Exception:
        pass
    return ft


def adatta(d, testo, maxw, size, peso="Bold", minimo=26):
    """Rimpicciolisce il testo finche' entra; se non entra neanche al minimo, lo taglia con «…»."""
    while size > minimo and d.textlength(testo, font=f(size, peso)) > maxw:
        size -= 2
    ft = f(size, peso)
    while d.textlength(testo, font=ft) > maxw and len(testo) > 2:
        testo = testo[:-2].rstrip() + "…"
    return testo, ft


def base(etichetta, piede="Top 8 and teams on rAKings VGC"):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    passo, strisce = 54, [(228, 30, 52), (16, 12, 12), (248, 246, 240)]   # righe oblique: rosso, nero, bianco a giro
    for k, x in enumerate(range(-H, W + passo, passo)):
        d.polygon([(x, H), (x + passo, H), (x + passo + H, 0), (x + H, 0)], fill=strisce[k % 3])
    velo = Image.new("RGBA", (W, H), (0, 0, 0, 0))     # riquadro scuro (un po' trasparente) dove sta il testo: si legge sempre
    ImageDraw.Draw(velo).rounded_rectangle([34, 152, W - 34, H - 34], 40, fill=BG + (232,))
    im = Image.alpha_composite(im.convert("RGBA"), velo).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([60, 64, 60 + d.textlength(etichetta, font=f(34, "ExtraBold")) + 56, 124], 30, fill=GIALLO)
    d.text((88, 94), etichetta, font=f(34, "ExtraBold"), fill=INK, anchor="lm")
    lw = d.textlength("rAKings VGC", font=f(36, "ExtraBold"))
    d.rounded_rectangle([W - 60 - lw - 56, 64, W - 60, 124], 30, fill=BG)
    d.text((W - 60 - 28, 94), "rAKings VGC", font=f(36, "ExtraBold"), fill=GIALLO, anchor="rm")
    d.line([(60, H - 120), (W - 60, H - 120)], fill=LINE, width=3)
    d.text((60, H - 72), piede, font=f(30, "SemiBold"), fill=GRIGIO, anchor="lm")
    return im, d


def top8_vecchio(titolo, negozio, citta, data, nomi, out):
    """titolo: tipo di torneo; nomi: dal 1° all'8° (gli stessi gia' pubblicati sul sito). Se sono meno di 8 si mostrano solo quelli."""
    im, d = base("TOP 8")
    t, ft = adatta(d, titolo, W - 120, 84, "ExtraBold")
    d.text((70, 214), t, font=ft, fill=BIANCO, anchor="lm")
    t, ft = adatta(d, negozio, W - 120, 50, "Bold")
    d.text((70, 292), t, font=ft, fill=GIALLO, anchor="lm")
    d.text((70, 346), "%s · %s" % (citta, data), font=f(36, "Medium"), fill=GRIGIO, anchor="lm")
    y = 392
    nomi = [str(n or "").strip() or "—" for n in nomi][:8]
    for i, n in enumerate(nomi):
        h = 136 if i == 0 else 80
        d.rounded_rectangle([60, y, W - 60, y + h], 22, fill=CARD, outline=GIALLO if i == 0 else LINE, width=4 if i == 0 else 2)
        col = [ORO, ARGENTO, BRONZO, BRONZO][i] if i < 4 else GRIGIO
        cx, cy = 60 + 70, y + h // 2
        r = 44 if i == 0 else 30
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        d.text((cx, cy + 2), str(i + 1), font=f(52 if i == 0 else 36, "ExtraBold"), fill=BG, anchor="mm")
        if i == 0:
            d.text((200, cy - 28), "WINNER", font=f(28, "ExtraBold"), fill=GIALLO, anchor="lm")
            t, ft = adatta(d, n or "—", W - 300, 60, "ExtraBold")
            d.text((200, cy + 22), t, font=ft, fill=BIANCO, anchor="lm")
        else:
            t, ft = adatta(d, n or "—", W - 300, 44, "Bold")
            d.text((200, cy + 2), t, font=ft, fill=BIANCO, anchor="lm")
        y += h + 12
    im.save(out, "JPEG", quality=92)


def money(nome, premio, quando, dove, out):
    """Torneo con premio in denaro: nome, premio (es. "500 €"), data/ora e piattaforma."""
    im, d = base("MONEY TOURNAMENT", "Every tournament on rAKings VGC")
    d.text((60, 250), "Prize pool", font=f(44, "SemiBold"), fill=GRIGIO, anchor="lm")
    t, ft = adatta(d, premio, W - 120, 220, "ExtraBold", 80)
    d.text((54, 410), t, font=ft, fill=GIALLO, anchor="lm")
    d.line([(60, 560), (W - 60, 560)], fill=LINE, width=3)
    righe, parole = [], nome.split()
    while parole and len(righe) < 3:                    # nome del torneo su massimo 3 righe
        r = parole.pop(0)
        while parole and d.textlength(r + " " + parole[0], font=f(76, "ExtraBold")) <= W - 120:
            r += " " + parole.pop(0)
        righe.append(r)
    if parole:
        righe[-1] = adatta(d, righe[-1] + " " + " ".join(parole), W - 120, 76, "ExtraBold", 76)[0]
    y = 650
    for r in righe:
        d.text((60, y), r, font=f(76, "ExtraBold"), fill=BIANCO, anchor="lm")
        y += 92
    y += 40
    for ic, txt in (("When", quando), ("Where", dove)):
        d.rounded_rectangle([60, y, W - 60, y + 110], 22, fill=CARD, outline=LINE, width=2)
        d.text((96, y + 55), ic, font=f(32, "SemiBold"), fill=GRIGIO, anchor="lm")
        t, ft = adatta(d, txt, W - 400, 42, "Bold")
        d.text((W - 96, y + 55), t, font=ft, fill=BIANCO, anchor="rm")
        y += 130
    im.save(out, "JPEG", quality=92)


if __name__ == "__main__":   # prova: python3 social_img.py  -> crea prova_top8.jpg e prova_money.jpg
    top8("Sfida di Lega", "Games Academy Roma", "Roma", "14 novembre 2026",
         ["Marco Rossi", "Giulia B.", "Luca Bianchi", "Shadow", "Andrea Verdi", "F.M.", "Paolo Ferrari", "Sara Colombo"], "prova_top8.jpg")
    money("VGC Italia Winter Cup Reg H", "500 €", "Sabato 21 novembre · 15:00", "Limitless", "prova_money.jpg")


# ======================= MONEY TOURNAMENT DELLA SETTIMANA + REGIONALI E VR (2026-11-16) =======================
# Formato 4:5 (1080x1350, quello che Instagram mostra piu' grande nel feed) diviso da una diagonale (da angolo ad angolo)
# in due triangoli con i colori del sito.
# Caratteri «da gioco» (licenza libera OFL), alternati una slide si' e una no: Russo One / Chakra Petch; titoli in Bungee.
import re as _re, glob as _glob, hashlib as _hl

# Caratteri «simpatici» (stile Halloween, tutti a licenza libera, cartella caratteri/): ogni torneo ne riceve uno a caso,
# sempre lo stesso per lo stesso torneo, e mai uguale a quello dell'altro torneo nella stessa slide.
DIVERTENTI = sorted(_glob.glob(os.path.join(QUI, "caratteri", "*.ttf")))


def carattere_per(nome, evita=None):
    if not DIVERTENTI:
        return None
    i = int(_hl.sha1(str(nome).encode("utf-8")).hexdigest()[:8], 16) % len(DIVERTENTI)
    if DIVERTENTI[i] == evita and len(DIVERTENTI) > 1:
        i = (i + 1) % len(DIVERTENTI)
    return DIVERTENTI[i]

Q, QH = 1080, 1350     # larghezza e altezza (4:5)


# ======================= ONDA AL POSTO DELLA DIAGONALE (post VR e carosello money, 2026-12-16) =======================
# L'onda va da un angolo all'altro (in alto a destra -> in basso a sinistra) e ondeggia 2,5 volte ai lati della diagonale:
# passa dagli angoli e dal punto dell'uovo (60% del percorso), quindi l'uovo resta nello stesso punto di prima.
ONDA_AMP, ONDA_GIRI = 30, 2.5
_ONDA = {}


def onda_punti(Q_, QH_, n=600):
    import math
    L = math.hypot(Q_, QH_)
    nx, ny = QH_ / L, Q_ / L          # verso perpendicolare alla diagonale
    pts = []
    for i in range(n + 1):
        t = i / n
        o = ONDA_AMP * math.sin(2 * math.pi * ONDA_GIRI * t)
        pts.append((Q_ * (1 - t) + o * nx, QH_ * t + o * ny))
    return pts


def _onda_x(y, piu_a_sinistra=True):
    """x dell'onda tra y-40 e y+40: la piu' a sinistra (spazio del triangolo in alto) o la piu' a destra (triangolo in basso)."""
    k = (Q, QH)
    if k not in _ONDA:
        _ONDA[k] = onda_punti(Q, QH, 400)
    xs = [px for px, py in _ONDA[k] if y - 40 <= py <= y + 40] or [Q - y * Q / QH]
    return min(xs) if piu_a_sinistra else max(xs)


def _xd(y):
    """x dell'onda all'altezza y (spazio libero a sinistra): i testi si stringono seguendo la curva."""
    return _onda_x(y, True)


def _xr(y):
    """spazio a destra dell'onda all'altezza y (triangolo in basso a destra)."""
    return Q - _onda_x(y, False)
F_A = os.path.join(QUI, "RussoOne-Regular.ttf")
F_B = os.path.join(QUI, "ChakraPetch-Bold.ttf")
F_T = os.path.join(QUI, "Bungee-Regular.ttf")
MARRONE, ROSSO, ORO2, AZZURRO, GIALLO2 = (42, 17, 22), (214, 52, 70), (255, 200, 58), (134, 216, 240), (255, 210, 31)
NOTTE = (20, 10, 12)


def ft(path, size):
    return ImageFont.truetype(path, size)


def pulito(t):
    """Via emoji e simboli che i caratteri non hanno (resterebbero quadratini)."""
    t = _re.sub(r"[^\w\s\-.,:;!?'\"&()/#+€$£%@|·–—]", " ", str(t or ""), flags=_re.UNICODE)
    return _re.sub(r"\s+", " ", t).strip(" -|·") or "Torneo"


def a_capo(d, testo, font, larghezze, max_righe):
    """Divide il testo in righe; larghezze[i] = spazio disponibile per la riga i (nel triangolo si stringe)."""
    parole, righe = testo.split(), []
    while parole and len(righe) < max_righe:
        w = larghezze[min(len(righe), len(larghezze) - 1)]
        r = parole.pop(0)
        while parole and d.textlength(r + " " + parole[0], font=font) <= w:
            r += " " + parole.pop(0)
        while d.textlength(r, font=font) > w and len(r) > 3:
            r = r[:-2].rstrip() + "…"
        righe.append(r)
    if parole and righe:
        r = righe[-1]
        while d.textlength(r + "…", font=font) > larghezze[min(len(righe) - 1, len(larghezze) - 1)] and len(r) > 3:
            r = r[:-1]
        righe[-1] = r.rstrip() + "…"
    return righe


def a_capo_intero(d, testo, font_path, grande, piccolo, larghezze_per, max_righe):
    """Come a_capo, ma invece di tagliare con «…» rimpicciolisce il carattere finche' il testo sta tutto
    (larghezze_per(size) = larghezze delle righe per quel carattere). Sotto «piccolo» taglia comunque."""
    size = grande
    while True:
        f = ft(font_path, size)
        righe = a_capo(d, testo, f, larghezze_per(size), max_righe)
        if not any(r.endswith("…") for r in righe) or size <= piccolo:
            return f, righe
        size -= 4


def _diagonale(colA, colB):
    """Sfondo a due colori diviso dall'onda (con il filo bianco). Disegnato a 3 volte e rimpicciolito: curva liscia."""
    k = 3
    pts = [(x * k, y * k) for x, y in onda_punti(Q, QH)]
    big = Image.new("RGB", (Q * k, QH * k), colB)
    dk = ImageDraw.Draw(big)
    dk.polygon([(0, 0)] + pts, fill=colA)                       # parte in alto a sinistra
    dk.line(pts, fill=(255, 255, 255), width=10 * k, joint="curve")
    im = big.resize((Q, QH), Image.LANCZOS)
    return im, ImageDraw.Draw(im)


def _alt(d, font, testo="ÀgHy"):
    """Altezza vera di una riga in quel carattere (i caratteri «simpatici» hanno misure molto diverse tra loro)."""
    l, t, r, b = d.textbbox((0, 0), testo, font=font)
    return b - t, t


def _blocco(d, t, font_path, alto, colore_testo, colore_premio, fondo=0, fun=None):
    """Un torneo dentro il suo triangolo. alto=True: triangolo in alto a sinistra (testo da sinistra, dall'alto);
    alto=False: triangolo in basso a destra (testo allineato a destra, dal basso). Le righe si stringono seguendo la diagonale."""
    m = 64
    fp = fun or font_path   # premio e nome nel carattere «simpatico» del torneo; posizione, data e piattaforma restano ben leggibili
    premio, nome, quando, dove, pos = t["premio"], pulito(t["nome"]), t["quando"], t.get("dove") or "", t["pos"]
    f_pos, f_in = ft(font_path, 34), ft(font_path, 32)
    f_pr = ft(fp, 100)
    while d.textlength(premio, font=f_pr) > 520 and f_pr.size > 46:
        f_pr = ft(fp, f_pr.size - 6)
    f_nm = ft(fp, 46)
    h_pr, o_pr = _alt(d, f_pr, premio)
    h_nm, o_nm = _alt(d, f_nm)
    h_in, o_in = _alt(d, f_in)
    gap_nm, gap = h_nm + 12, 14
    if alto:
        y = m
        d.text((m, y), "#%d" % pos, font=f_pos, fill=colore_testo); y += 50
        d.text((m, y - o_pr), premio, font=f_pr, fill=colore_premio); y += h_pr + 22
        larg = [max(200, _xd(y + i * gap_nm + h_nm) - m - 50) for i in range(3)]
        for r in a_capo(d, nome, f_nm, larg, 3):
            d.text((m, y - o_nm), r, font=f_nm, fill=colore_testo); y += gap_nm
        y += 8
        for r in (quando, dove):
            if r and _xd(y + h_in) - m - 50 > d.textlength(r, font=f_in):
                d.text((m, y - o_in), r, font=f_in, fill=colore_testo); y += h_in + 12
    else:
        y = QH - m - fondo
        for r in [r for r in (dove, quando) if r]:
            y -= h_in
            d.text((Q - m, y - o_in), r, font=f_in, fill=colore_testo, anchor="ra")
            y -= 12
        y -= 8
        righe = a_capo(d, nome, f_nm, [max(200, _xr(y - (i + 1) * gap_nm) - m - 50) for i in range(3)], 3)
        for r in reversed(righe):
            y -= gap_nm
            d.text((Q - m, y - o_nm), r, font=f_nm, fill=colore_testo, anchor="ra")
        y -= h_pr + 22
        d.text((Q - m, y - o_pr), premio, font=f_pr, fill=colore_premio, anchor="ra")
        y -= 50
        d.text((Q - m, y), "#%d" % pos, font=f_pos, fill=colore_testo, anchor="ra")


# Colori del sito (i temi dell'app), scuri e chiari: ogni torneo ne riceve uno a caso, cosi' i post non sono tutti uguali.
# Colori accesi (2026-11-16): «forti» con testo bianco e «chiari» con testo scuro; niente rosa, al suo posto il viola.
FORTI = [(235, 28, 58), (124, 58, 237), (37, 99, 235), (5, 150, 105), (8, 145, 178)]
CHIARI = [(255, 210, 31), (125, 211, 252), (190, 242, 100), (196, 181, 253), (110, 231, 183), (255, 237, 74)]
TAVOLOZZA = FORTI + CHIARI


def chiaro(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] > 150


def inchiostro(c):
    """Colori del testo leggibili su quello sfondo: (testo, premio)."""
    return ((29, 12, 16), (200, 20, 60)) if chiaro(c) else ((255, 246, 247), ORO2)


def assegna_caratteri(tornei, seme):
    """Un carattere «simpatico» diverso per ogni torneo del carosello: si mescolano tutti e si usano a giro,
    cosi' nello stesso post non si ripetono finche' non sono finiti (e i due tornei della stessa slide sono sempre diversi)."""
    import random as _r
    l = list(DIVERTENTI)
    if not l:
        return
    _r.Random(seme).shuffle(l)
    scuri = list(FORTI)
    chiari = list(CHIARI)
    _r.Random(seme + "s").shuffle(scuri)
    _r.Random(seme + "c").shuffle(chiari)
    ns = nc = 0
    for i, t in enumerate(tornei):
        t["fun"] = l[i % len(l)]
        # colore a caso per ogni torneo; nella stessa slide uno scuro e uno chiaro (o rosso), che si scambiano di posto
        # una slide si' e una no: le due meta' si distinguono sempre bene
        scuro = i == 0 and False or (((i - 1) // 2 + (i - 1) % 2) % 2 == 0 if i else False)
        if scuro:
            t["col"] = scuri[ns % len(scuri)]; ns += 1
        else:
            t["col"] = chiari[nc % len(chiari)]; nc += 1


def _settimana_copertina(settimana, primo, totale, out):
    cb = primo.get("col") or NOTTE
    im, d = _diagonale(MARRONE, cb)
    d.text((64, 64), "MONEY", font=ft(F_T, 104), fill=ORO2)
    d.text((64, 176), "TOURNAMENT", font=ft(F_T, 64), fill=(255, 246, 247))
    d.text((64, 262), "OF THE WEEK", font=ft(F_B, 42), fill=(255, 246, 247))
    d.text((64, 312), settimana, font=ft(F_B, 42), fill=ORO2)
    d.text((64, 380), "rAKings VGC", font=ft(F_T, 32), fill=(255, 246, 247))
    tx, pr = inchiostro(cb)
    _blocco(d, primo, F_A, False, tx, pr, fondo=110 if totale > 1 else 0, fun=primo.get("fun") or carattere_per(primo["nome"]))
    if totale > 1:
        d.text((Q - 64, QH - 70), "swipe: %d more  >>" % (totale - 1), font=ft(F_B, 38), fill=pr, anchor="ra")
    im.save(out, "JPEG", quality=90)


def _settimana_slide(n, coppia, out):
    """n = numero della slide (dalla 2): una si' e una no cambiano carattere e colori, per non essere monotoni."""
    pari = n % 2 == 0
    ca = coppia[0].get("col") or (MARRONE if pari else ROSSO)
    cb = coppia[1].get("col") if len(coppia) > 1 and coppia[1].get("col") else (ROSSO if pari else MARRONE)
    if cb == ca:
        cb = MARRONE if ca != MARRONE else ROSSO
    im, d = _diagonale(ca, cb)
    fnt = F_A if pari else F_B
    f1 = coppia[0].get("fun") or carattere_per(coppia[0]["nome"])
    _blocco(d, coppia[0], fnt, True, *inchiostro(ca), fun=f1)
    if len(coppia) > 1:
        _blocco(d, coppia[1], fnt, False, *inchiostro(cb), fun=coppia[1].get("fun") or carattere_per(coppia[1]["nome"], evita=f1))
    else:
        d.text((Q - 64, QH - 80), "rAKings VGC", font=ft(F_T, 40), fill=inchiostro(cb)[0], anchor="ra")
    im.save(out, "JPEG", quality=90)


# ======================= CORNICE «rAKings» (2026-12-16) =======================
# Strisce oblique: colore della sezione e rosso, separate da un filo bianco sottile; uovo al centro, sulla diagonale.
# Serve a riconoscere i nostri post nel profilo e a farli notare se qualcuno li ripubblica.
# Post 4:5 (il massimo che accetta l'API di Instagram): nel profilo Instagram li mostra in 3:4 e taglia ~34 px per lato,
# quindi i lati sono piu' larghi (48 px) di sopra e sotto (14 px): nella griglia del profilo la cornice appare uguale ovunque.
ROSSO_CORNICE = (225, 29, 46)
CORNICE_LATI, CORNICE_SU = 48, 14   # cornice sottile (2026-12-16): nella griglia del profilo resta ~14 px per lato
STRISCIA, FILO = 30, 3
UOVO = os.path.join(QUI, "logo-egg.webp")


def _strisce(W, H, c1, c2, larga=None, filo=None):
    larga = STRISCIA if larga is None else larga
    filo = FILO if filo is None else filo
    b = Image.new("RGB", (W, H), c2)
    d = ImageDraw.Draw(b)
    per = 2 * (larga + filo)
    def banda(x, w, c):
        d.polygon([(x, 0), (x + w, 0), (x + w - H, H), (x - H, H)], fill=c)
    for x in range(-H, W + H, per):
        banda(x, larga, c1)
        banda(x + larga, filo, (255, 255, 255))
        banda(x + 2 * larga + filo, filo, (255, 255, 255))
    return b


ARANCIO_CORNICE = (255, 122, 26)


def colore_major(nome):
    """Sfondo delle storie per tipo di torneo: Regionali rossi, Special gialli, Internazionali (e Mondiali) arancioni."""
    n = str(nome or "").lower()
    if "international" in n or "internazional" in n or "world" in n or "mondial" in n:
        return ARANCIO_CORNICE
    if "special" in n:
        return GIALLO2
    return ROSSO_CORNICE


def cornice(contenuto, col, lati=None, su=None, col2=ROSSO_CORNICE):
    """Mette il contenuto dentro la cornice a strisce (colore della sezione + rosso)."""
    lati = CORNICE_LATI if lati is None else lati
    su = CORNICE_SU if su is None else su
    W, H = contenuto.width + 2 * lati, contenuto.height + 2 * su
    im = _strisce(W, H, col, col2)
    im.paste(contenuto, (lati, su))
    return im


PARDINI = os.path.join(QUI, "icone", "pardini.png")   # logo di Francesco (versione col pallino rosso e nero)
LOGO_FRANCESCO = False   # spento: si accende solo quando Francesco da' il suo logo (poi basta mettere True e il file giusto)


def logo_bordato(path, alto, spess):
    """Logo con un contorno bianco che segue la sua forma (come la diagonale). Disegnato a 3 volte e poi rimpicciolito."""
    from PIL import ImageFilter
    e = Image.open(path).convert("RGBA")
    e = e.crop(e.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox())
    sc = 3
    e = e.resize((int(alto * sc * e.width / e.height), alto * sc), Image.LANCZOS)
    pad = spess * sc + 4
    W, H = e.width + 2 * pad, e.height + 2 * pad
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base.alpha_composite(e, (pad, pad))
    forma = base.getchannel("A").point(lambda v: 255 if v > 200 else 0)
    bordo = forma.filter(ImageFilter.MaxFilter(2 * spess * sc + 1)).filter(ImageFilter.GaussianBlur(1.2))
    u = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    u.putalpha(bordo)
    u.alpha_composite(base)
    return u.resize((W // sc, H // sc), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1, percent=70, threshold=2))


def posti_loghi(W, H, storia):
    """Uovo rAKings (e, se acceso, il logo di Francesco) sulla diagonale in alto a destra: [(file, y del centro, altezza)]."""
    if storia:
        p = [(UOVO, 0.125 * H, 150), (PARDINI, 0.125 * H + 175, 128)]
    else:
        p = [(UOVO, 0.13 * H, 128), (PARDINI, 0.13 * H + 150, 108)]
    return p if LOGO_FRANCESCO else p[:1]


def riserva_loghi(y, h, W, H, storia):
    """Quanto stringere una riga di testo (da y a y+h) perche' non finisca sotto i loghi della diagonale."""
    r = 0
    for _f, yc, alto in posti_loghi(W, H, storia):
        if y < yc + alto / 2 + 14 and y + h > yc - alto / 2 - 14:
            r = max(r, alto * 0.62 + 24)
    return r


def metti_loghi(im, storia):
    """Mette i loghi sull'immagine (senza cornice), centrati sulla diagonale (da in alto a destra a in basso a sinistra)."""
    W, H = im.size
    for f, yc, alto in posti_loghi(W, H, storia):
        try:
            u = logo_bordato(f, alto, 8)
        except Exception:
            continue   # se manca un file il post esce lo stesso
        xc = W * (1 - yc / H)
        im.paste(u, (int(xc - u.width / 2), int(yc - u.height / 2)), u)
    return im


def uovo_sulla_diagonale(im, cx, cy, alto, spess):
    """Come uovo_centro, ma con il centro dell'uovo nel punto (cx, cy)."""
    tmp = Image.new("RGBA", (int(alto * 1.6), int(alto * 1.4)), (0, 0, 0, 0))
    uovo_centro(tmp, alto, spess)
    im.paste(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)), tmp)
    return im


def uovo_centro(im, alto, spess):
    """Uovo al centro dell'immagine, sopra la diagonale, con un contorno bianco che segue la sua forma (come la diagonale).
    Disegnato a 3 volte la misura e poi rimpicciolito: bordi lisci e squame ben definite."""
    from PIL import ImageFilter
    try:
        e = Image.open(UOVO).convert("RGBA")
        e = e.crop(e.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox())   # via l'alone: il contorno aderisce
        sc = 3
        e = e.resize((int(alto * sc * e.width / e.height), alto * sc), Image.LANCZOS)
        pad = spess * sc + 4
        W, H = e.width + 2 * pad, e.height + 2 * pad
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        base.alpha_composite(e, (pad, pad))
        forma = base.getchannel("A").point(lambda v: 255 if v > 200 else 0)
        bordo = forma.filter(ImageFilter.MaxFilter(2 * spess * sc + 1)).filter(ImageFilter.GaussianBlur(1.2))
        u = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        u.putalpha(bordo)
        u.alpha_composite(base)
        u = u.resize((W // sc, H // sc), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1, percent=70, threshold=2))
        im.paste(u, ((im.width - u.width) // 2, (im.height - u.height) // 2), u)
    except Exception:
        pass   # senza il file dell'uovo il post esce lo stesso
    return im


def evento(tipo, nome, riga1, riga2, riga3, out):
    """Post 4:5 di un VR (azzurro) o un Regionale (giallo), dentro la cornice rAKings."""
    global Q, QH
    col = GIALLO2 if tipo == "regionale" else AZZURRO
    vecchi = (Q, QH)
    Q, QH = Q - 2 * CORNICE_LATI, QH - 2 * CORNICE_SU     # il disegno si fa nello spazio dentro la cornice
    try:
        dentro = _evento(tipo, nome, riga1, riga2, riga3)
    finally:
        Q, QH = vecchi
    im = cornice(dentro, col)
    f = 0.6   # uovo sulla diagonale, un po' sotto il centro: nella parte vuota, lontano dal testo
    uovo_sulla_diagonale(im, CORNICE_LATI + (Q - 2 * CORNICE_LATI) * (1 - f), CORNICE_SU + (QH - 2 * CORNICE_SU) * f, 170, 8)
    im.save(out, "JPEG", quality=90)


def _evento(tipo, nome, riga1, riga2, riga3):
    """Disegno del post (senza cornice): il testo resta nel triangolo scuro in alto a sinistra, ogni riga segue la diagonale."""
    col = GIALLO2 if tipo == "regionale" else AZZURRO
    im, d = _diagonale(NOTTE, col)
    m = 64
    def spazio(y, h):   # larghezza libera nel triangolo in alto a sinistra, per una riga alta h che parte a y
        return _xd(y + h) - m - 40
    etichetta = "REGIONAL" if tipo == "regionale" else "VICTORY ROAD"
    f_et = ft(F_T, 64)
    while d.textlength(etichetta, font=f_et) > spazio(64, f_et.size) and f_et.size > 30:
        f_et = ft(F_T, f_et.size - 4)
    d.text((m, 64), etichetta, font=f_et, fill=col)
    y = 64 + f_et.size + 40
    f_nm, righe_nm = a_capo_intero(d, pulito(nome), carattere_per(nome) or F_A, 62, 44, lambda z: [spazio(y + i * (z + 10), z) for i in range(3)], 3)
    for r in righe_nm:
        d.text((m, y), r, font=f_nm, fill=(255, 246, 247)); y += f_nm.size + 10
    y += 12
    for r in (riga1, riga2):
        if not r:
            continue
        f = ft(F_B, 42)
        for rr in a_capo(d, r, f, [spazio(y + i * 52, 42) for i in range(2)], 2):
            d.text((m, y), rr, font=f, fill=(255, 246, 247)); y += 52
    if riga3:
        d.text((Q - m, QH - 150), riga3, font=ft(F_B, 52), fill=NOTTE, anchor="ra")
    f_rk = ft(F_T, 40)
    d.text((Q - m, QH - 80), "rAKings VGC", font=f_rk, fill=NOTTE, anchor="ra")
    return im


# ======================= STORIA: VINCITORE + SQUADRA + TOP 8 (Regionali e VR, 2026-11-16) =======================
# Verticale 1080x1920, diagonale da angolo ad angolo, colori della sezione (giallo Regionali, azzurro VR).
# Squadra del vincitore: nome dei 6 Pokemon + bollini dei tipi (stessi colori e sigle del sito), SENZA immagini ufficiali.
SW, SH = 1080, 1920
# tipi in inglese (pubblico internazionale), colori uguali al sito
TIPI = {k: (k.upper(), v) for k, v in {"Normal": "#A8A77A", "Fire": "#EE8130", "Water": "#6390F0", "Electric": "#F7D02C",
        "Grass": "#7AC74C", "Ice": "#96D9D6", "Fighting": "#C22E28", "Poison": "#A33EA1", "Ground": "#E2BF65", "Flying": "#A98FF3",
        "Psychic": "#F95587", "Bug": "#A6B91A", "Rock": "#B6A136", "Ghost": "#735797", "Dragon": "#6F35FC", "Dark": "#705746",
        "Steel": "#B7B7CE", "Fairy": "#D685AD"}.items()}


def ordinale(n):
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def storia(tipo, evento, data, vincitore, paese, squadra, top8, out):
    """Storia del vincitore dentro la cornice rAKings: colore per tipo (Regionali rossi, Special gialli, Internazionali
    arancioni, VR azzurri) e uovo sulla diagonale, nello spazio libero tra il vincitore e il riquadro della squadra."""
    global SW, SH
    col = colore_major(evento) if tipo == "regionale" else AZZURRO
    vecchi = (SW, SH)
    SW, SH = SW - 2 * CORNICE_SU, SH - 2 * CORNICE_SU
    try:
        dentro, y_uovo, libero = _storia(tipo, evento, data, vincitore, paese, squadra, top8, col)
        x_uovo = SW * (1 - y_uovo / SH)          # punto della diagonale a quell'altezza
    finally:
        SW, SH = vecchi
    col2 = NOTTE if col == ROSSO_CORNICE else ROSSO_CORNICE
    cornice(dentro, col, CORNICE_SU, CORNICE_SU, col2).save(out, "JPEG", quality=90)


def _storia(tipo, evento, data, vincitore, paese, squadra, top8, col):
    im = Image.new("RGB", (SW, SH), col)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (SW, 0), (0, SH)], fill=NOTTE)
    d.line([(SW, 0), (0, SH)], fill=(255, 255, 255), width=10)
    m = 70
    def spazio(y, h):   # larghezza libera nel triangolo scuro in alto a sinistra (senza finire sotto i loghi)
        return SW * (1 - (y + h) / SH) - m - 30 - riserva_loghi(y, h, SW, SH, True)
    d.text((m, 80), etichetta_major(tipo, evento), font=ft(F_T, 64), fill=col)
    y = 180
    f_ev = ft(F_A, 48)
    for r in a_capo(d, pulito(evento), f_ev, [spazio(y + i * 60, 48) for i in range(2)], 2):
        d.text((m, y), r, font=f_ev, fill=(255, 246, 247)); y += 60
    d.text((m, y + 6), data, font=ft(F_B, 38), fill=(255, 246, 247)); y += 90
    d.text((m, y), "WINNER", font=ft(F_T, 46), fill=col); y += 70
    fun = carattere_per(vincitore) or F_A
    f_v = ft(fun, 86)
    righe = a_capo(d, pulito(vincitore), f_v, [spazio(y + i * 96, 86) for i in range(2)], 2)
    for r in righe:
        h, o = _alt(d, f_v, r)
        d.text((m, y - o), r, font=f_v, fill=(255, 246, 247)); y += max(h, 70) + 22
    if paese:
        d.text((m, y), paese, font=ft(F_B, 40), fill=col); y += 60
    # squadra: riquadro scuro sopra la diagonale, 2 colonne x 3 righe
    y_testo = y
    y = max(y + 10, 780)
    box = (m - 20, y, SW - m + 20, y + 3 * 128 + 40)
    d.rounded_rectangle(box, 30, fill=(31, 13, 16), outline=col, width=4)
    f_pk, f_ty = ft(F_B, 40), ft(F_B, 24)
    larg_col = (box[2] - box[0] - 60) // 2
    for i, (nome, tipi) in enumerate(squadra[:6]):
        cx = box[0] + 30 + (i % 2) * (larg_col + 20)
        cy = y + 30 + (i // 2) * 128
        n = nome
        while d.textlength(n, font=f_pk) > larg_col - 10 and len(n) > 3:
            n = n[:-2] + "…"
        d.text((cx, cy), n, font=f_pk, fill=(255, 246, 247))
        x = cx
        for t in tipi[:2]:
            sig, hx = TIPI.get(t, (t[:3].upper(), "#888888"))
            c = _hex(hx)
            w = d.textlength(sig, font=f_ty) + 24
            d.rounded_rectangle((x, cy + 52, x + w, cy + 88), 18, fill=c)
            d.text((x + w / 2, cy + 70), sig, font=f_ty, fill=(29, 12, 16) if chiaro(c) else (255, 255, 255), anchor="mm")
            x += w + 10
    # Top 8 dal 2° all'8°: nel triangolo colorato in basso a destra
    y = box[3] + 40
    d.text((SW - m, y), "TOP 8", font=ft(F_T, 50), fill=NOTTE, anchor="ra"); y += 72
    f_t8 = ft(F_A, 44)
    for pos, nome, pa in top8[:7]:
        if y > SH - 175:   # mai sopra «Full results…» in fondo
            break
        t = "%s %s  %s" % (pulito(nome), "(%s)" % pa if pa else "", ordinale(pos))
        f_t8 = ft(F_A, 44)
        while d.textlength(t, font=f_t8) > SW * (y / SH) - m - 40 and f_t8.size > 36:   # prima rimpicciolisce, poi taglia
            f_t8 = ft(F_A, f_t8.size - 2)
        while d.textlength(t, font=f_t8) > SW * (y / SH) - m - 40 and len(t) > 8:
            nome = nome[:-2]
            t = "%s… %s  %s" % (pulito(nome), "(%s)" % pa if pa else "", ordinale(pos))
        d.text((SW - m, y), t, font=f_t8, fill=NOTTE, anchor="ra"); y += 60
    d.text((SW - m, SH - 118), "Full results in the app: link in bio", font=ft(F_B, 32), fill=NOTTE, anchor="ra")
    d.text((SW - m, SH - 70), "rAKings VGC", font=ft(F_T, 40), fill=NOTTE, anchor="ra")
    return metti_loghi(im, True), (y_testo + box[1]) / 2, box[1] - y_testo


# ======================= STORIA ANNUNCIO: Regionale tra 2 giorni / domani / oggi (2026-11-27) =======================
# Stesso stile del post, ma verticale 1080x1920: la storia sparisce dopo 24 ore e non resta in bacheca.
def evento_storia(tipo, nome, riga1, riga2, riga3, out):
    """Storia 9:16 di un Regionale o un VR, dentro la cornice rAKings (stesso spessore su tutti i lati)."""
    global SW, SH
    col = GIALLO2 if tipo == "regionale" else AZZURRO
    if tipo == "regionale":
        col = colore_major(nome)
    elif tipo == "gc":
        col = (255, 255, 255)     # Global Challenge: il suo colore, il bianco
    vecchi = (SW, SH)
    SW, SH = SW - 2 * CORNICE_SU, SH - 2 * CORNICE_SU
    try:
        dentro = _evento_storia(tipo, nome, riga1, riga2, riga3, col)
    finally:
        SW, SH = vecchi
    col2 = NOTTE if col == ROSSO_CORNICE else ROSSO_CORNICE   # cornice: colore dello sfondo + rosso (nero se lo sfondo e' rosso)
    uovo_centro(cornice(dentro, col, CORNICE_SU, CORNICE_SU, col2), 231, 10).save(out, "JPEG", quality=90)   # annunci: uovo al centro


def etichetta_major(tipo, nome):
    if tipo == "gc":
        return "GLOBAL CHALLENGE"
    if tipo != "regionale":
        return "VICTORY ROAD"
    n = str(nome or "").lower()
    return "INTERNATIONAL" if "international" in n else "WORLDS" if "world" in n else "SPECIAL EVENT" if "special" in n else "REGIONAL"


def _evento_storia(tipo, nome, riga1, riga2, riga3, col=None):
    col = col or (GIALLO2 if tipo == "regionale" else AZZURRO)
    im = Image.new("RGB", (SW, SH), col)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (SW, 0), (0, SH)], fill=NOTTE)
    d.line([(SW, 0), (0, SH)], fill=(255, 255, 255), width=10)
    m = 70
    def spazio(y, h):   # larghezza libera nel triangolo scuro in alto a sinistra (senza finire sotto i loghi)
        return SW * (1 - (y + h) / SH) - m - 30
    et = etichetta_major(tipo, nome)
    f_et = ft(F_T, 76)
    while d.textlength(et, font=f_et) > spazio(110, f_et.size) and f_et.size > 40:
        f_et = ft(F_T, f_et.size - 4)
    d.text((m, 110), et, font=f_et, fill=col if col != (255, 255, 255) else (255, 255, 255))
    y = 250
    fun = carattere_per(nome) or F_A
    f_nm, righe_nm = a_capo_intero(d, pulito(nome), fun, 84, 56, lambda z: [spazio(y + i * (z + 16), z) for i in range(3)], 3)
    for r in righe_nm:
        h, o = _alt(d, f_nm, r)
        d.text((m, y - o), r, font=f_nm, fill=(255, 246, 247)); y += max(h, 70) + 30
    y += 20
    for r in (riga1, riga2):
        if not r:
            continue
        f = ft(F_B, 48)
        for rr in a_capo(d, r, f, [spazio(y + i * 62, 48) for i in range(2)], 2):
            d.text((m, y), rr, font=f, fill=(255, 246, 247)); y += 62
    if riga3:
        f3 = ft(F_T, 92)
        libero = SW - m - SW * 530 / SH - 24          # deve stare tutto nella parte colorata, a destra della diagonale
        while d.textlength(riga3.upper(), font=f3) > libero and f3.size > 40:
            f3 = ft(F_T, f3.size - 4)
        d.text((SW - m, SH - 530), riga3.upper(), font=f3, fill=NOTTE, anchor="ra")
    sotto = (("Official online tournament", "in Pokémon Champions", "Dates & reminders on rAKings VGC") if tipo == "gc"
             else ("Live pairings,", "Swiss standings & stats", "on rAKings VGC"))
    for i, t in enumerate(sotto):
        d.text((SW - m, SH - 390 + 60 * i), t, font=ft(F_B, 46), fill=NOTTE, anchor="ra")
    d.text((SW - m, SH - 175), "Free app: link in bio", font=ft(F_B, 38), fill=NOTTE, anchor="ra")
    f_rk = ft(F_T, 44)
    d.text((SW - m, SH - 100), "rAKings VGC", font=f_rk, fill=NOTTE, anchor="ra")
    return im


# ======================= TOP 8 DEI LOCALI (2026-11-16): tre fasce oblique rosso / nero / bianco =======================
def _top8(titolo, negozio, citta, data, nomi, out, squadre=None):
    """Top 8 dei locali (2026-12-16): sfondo a tre fasce oblique (rosso, nero, bianco). Nella fascia nera gli 8 giocatori
    uno sotto l'altro, tutti con lo stesso schema: posizione, nome e, sotto, i 6 Pokemon su due righe da tre con i bollini
    dei tipi (colori del sito) e lo strumento in grigio chiaro sotto il nome. Niente immagini ufficiali.
    squadre: lista per posizione (0 = vincitore) di [(nome, [tipi], strumento)] oppure None («Team not shared»)."""
    ROSSO_, NERO_, BIANCO_ = (228, 30, 52), (16, 12, 12), (248, 246, 240)
    import math
    # tre fasce divise da due onde morbide (non diagonali): rosso in alto, nero al centro, bianco in basso.
    # Disegnate a 3 volte e poi rimpicciolite, cosi' i bordi delle onde sono lisci.
    k = 3
    def onda(base, amp, giri, fase):
        return [(x * k, (base + amp * math.sin(2 * math.pi * giri * x / W + fase)) * k) for x in range(0, W + 1, 4)]
    su_ = onda(228, 20, 1.2, 0.3)          # rosso/nero
    giu = onda(1196, 12, 1.0, math.pi)     # nero/bianco: a sinistra l'onda sale, «rAKings VGC» resta nel bianco
    fondo = Image.new("RGB", (W * k, H * k), BIANCO_)
    dk = ImageDraw.Draw(fondo)
    dk.polygon([(0, 0), (W * k, 0)] + su_[::-1], fill=ROSSO_)
    dk.polygon(su_ + giu[::-1], fill=NERO_)
    im = fondo.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    m = 56
    # fascia rossa: torneo, negozio, citta' e data
    fp = f(30, "ExtraBold")
    d.rounded_rectangle([m, 32, m + d.textlength("TOP 8", font=fp) + 40, 74], 21, fill=GIALLO)
    d.text((m + 20, 53), "TOP 8", font=fp, fill=INK, anchor="lm")
    t, ft = adatta(d, titolo, W - 2 * m, 66, "ExtraBold", 44)
    d.text((m, 116), t, font=ft, fill=BIANCO_, anchor="lm")
    t, ft = adatta(d, negozio, W - 2 * m - 200, 34, "Bold", 24)
    d.text((m, 164), t, font=ft, fill=GIALLO, anchor="lm")
    x2 = m + d.textlength(t, font=ft) + 16
    t, ft = adatta(d, "· %s · %s" % (citta, data), max(80, W - m - x2), 26, "SemiBold", 20)
    d.text((x2, 166), t, font=ft, fill=BIANCO_, anchor="lm")
    # fascia nera: gli 8 giocatori
    nomi = [str(n or "").strip() or "—" for n in nomi][:8]
    squadre = list(squadre or []) + [None] * 8
    y, h = 276, 114
    xn = m + 62
    colw = (W - m - xn) // 3
    for i, n in enumerate(nomi):
        if i:
            d.line([(m, y - 7), (W - m, y - 7)], fill=(52, 44, 44), width=2)
        col_r = (255, 200, 40) if i == 0 else GIALLO if i < 4 else (190, 180, 170)
        d.text((m + 18, y + 20), str(i + 1), font=f(40, "ExtraBold"), fill=col_r, anchor="mm")
        t, ft = adatta(d, n, colw * 2 - 10, 32 if i == 0 else 30, "ExtraBold" if i == 0 else "Bold", 22)
        d.text((xn, y + 20), t, font=ft, fill=GIALLO if i == 0 else BIANCO_, anchor="lm")
        if i == 0:
            xw = xn + d.textlength(t, font=ft) + 14
            fw = f(18, "ExtraBold")
            ww = d.textlength("WINNER", font=fw) + 20
            d.rounded_rectangle((xw, y + 7, xw + ww, y + 33), 13, fill=GIALLO)
            d.text((xw + ww / 2, y + 20), "WINNER", font=fw, fill=INK, anchor="mm")
        sq = squadre[i]
        if sq:
            for k, (pn, tipi, item) in enumerate(sq[:6]):
                cx = xn + (k % 3) * colw
                cy = y + 44 + (k // 3) * 35
                x = cx
                for tp in (tipi or [])[:2]:
                    c = _hex(TIPI.get(tp, (None, "#888888"))[1])
                    d.ellipse((x, cy - 8, x + 16, cy + 8), fill=c)
                    x += 19
                t, ft = adatta(d, pn, colw - 46, 20, "SemiBold", 15)
                d.text((cx + 40, cy), t, font=ft, fill=(236, 230, 226), anchor="lm")
                if item:   # strumento in piccolo, grigio chiaro, sotto il Pokemon
                    t, ft = adatta(d, item, colw - 46, 15, "Medium", 12)
                    d.text((cx + 40, cy + 16), t, font=ft, fill=(160, 152, 150), anchor="lm")
        else:
            d.text((xn, y + 66), "Team not shared", font=f(20, "SemiBold"), fill=(120, 110, 108), anchor="lm")
        y += h
    # fascia bianca
    d.text((m, H - 58), "rAKings VGC", font=f(40, "ExtraBold"), fill=NERO_, anchor="lm")
    d.text((m, H - 24), "Top 8 and teams in the app", font=f(20, "SemiBold"), fill=ROSSO_, anchor="lm")
    im.save(out, "JPEG", quality=92)


# ======================= CORNICE ANCHE SUGLI ALTRI POST DEL PROFILO (2026-12-16) =======================
# Nel profilo Instagram tutti i post hanno la stessa cornice: carosello dei money tournament (oro + rosso, uovo sulla diagonale come nei VR, su tutte le slide) e Top 8 dei locali (nero + rosso, uovo piccolo in basso). Il disegno si fa nello spazio dentro la
# cornice (stesso modo dei post VR), poi si mette la cornice intorno.
def _incornicia(disegna, col, uovo_alto, *args):
    global Q, QH, W, H
    import tempfile
    vecchi = (Q, QH, W, H)
    Q, QH = Q - 2 * CORNICE_LATI, QH - 2 * CORNICE_SU
    W, H = Q, QH
    tmp = tempfile.mktemp(suffix=".jpg")
    try:
        disegna(*args, tmp)
        dentro = Image.open(tmp).convert("RGB")
        dentro.load()
    finally:
        Q, QH, W, H = vecchi
        try:
            os.remove(tmp)
        except OSError:
            pass
    im = cornice(dentro, col)
    if uovo_alto:   # uovo sulla diagonale nello stesso punto dei post VR: nella griglia del profilo sta sempre fermo
        yc = CORNICE_SU + 0.6 * dentro.height
        xc = CORNICE_LATI + dentro.width * (1 - 0.6)
        uovo_sulla_diagonale(im, xc, yc, uovo_alto, 8)
    return im


def settimana_copertina(settimana, primo, totale, out):
    _incornicia(_settimana_copertina, ORO2, 170, settimana, primo, totale).save(out, "JPEG", quality=90)


def settimana_slide(n, coppia, out):
    _incornicia(_settimana_slide, ORO2, 170, n, coppia).save(out, "JPEG", quality=90)   # uovo su tutte le slide: stesso modello


def top8(titolo, negozio, citta, data, nomi, out, squadre=None):
    """Top 8 dei locali dentro la cornice nera e rossa (filo bianco sottile tra le strisce); uovo piccolo in basso, accanto a «rAKings VGC»."""
    im = _incornicia(lambda *a: _top8(*a[:-1], a[-1], squadre=squadre), (16, 12, 12), 0, titolo, negozio, citta, data, nomi)
    d = ImageDraw.Draw(im)
    tl = d.textlength("rAKings VGC", font=f(40, "ExtraBold"))
    uovo_sulla_diagonale(im, CORNICE_LATI + 56 + tl + 34, im.height - CORNICE_SU - 58, 44, 4)
    im.save(out, "JPEG", quality=92)
