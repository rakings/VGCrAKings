#!/usr/bin/env python3
"""VGC Stats - raccolta dati dei regionali VGC: abbinamenti, risultati e classifica da RK9 (fonte originale), squadre dalla API di
Pokedata (pokedata.ovh/apiv3). Se RK9 non va o da' dati strani si usa solo Pokedata (riserva automatica, vedi RK9_ATTIVO).

L'autore di Pokedata ha dato il permesso di usare i suoi dati, anche in tempo reale.
Solo libreria standard. UNA richiesta per regionale (classifica + squadre + swiss tutto insieme).

Uso:
  python3 vgc_stats.py --list                    elenco di tutti i regionali (1 richiesta)
  python3 vgc_stats.py --id 1000076              PROVA su un regionale: non salva nulla
  python3 vgc_stats.py --id 1000076 --write      salva in vgcstats/1000076/
  python3 vgc_stats.py --auto --write            raccoglie i regionali IN CORSO e quelli finiti non ancora raccolti
  python3 vgc_stats.py --live --write --commit   controlli ripetuti finche' un regionale e' in corso (vedi sotto)
  python3 vgc_stats.py --live --max-cycles 1     PROVA: un solo controllo, non salva nulla
  python3 vgc_stats.py --cf-test                 PROVA di Cloudflare: carica i dati gia' presenti e dice se ha funzionato
Modo live (dal 21/11/2026, «a eventi»): pairings di un round nuovo -> pubblicati subito, poi 18 minuti di pausa (si gioca);
dopo la pausa controlla ogni 2 minuti: i risultati parziali si pubblicano a gruppi, appena un certo numero di tavoli ha il
risultato o dopo un tempo massimo (gruppo e tempo calcolati da soli in base alle pubblicazioni di Cloudflare rimaste nel mese e
ai regionali che mancano; almeno 2 minuti tra due pubblicazioni), il round chiuso (ultimo tavolo) e ogni risultato
della Top 8 si pubblicano SUBITO. Senza Cloudflare (o se il conteggio non si legge) i parziali restano ogni 10-12 minuti come prima.
Quando il regionale finisce salva e si chiude;
se non c'e' nessun regionale in corso si ferma subito. Si ferma da solo dopo 345 minuti (il flusso ne concede 355).
Cloudflare (facoltativo): se sono impostati CF_PAGES_PROJECT, CLOUDFLARE_API_TOKEN e CLOUDFLARE_ACCOUNT_ID, a ogni salvataggio con
dati nuovi i file vengono caricati anche su Cloudflare Pages (banda illimitata: regge anche tanta gente). Su GitHub allora si salva
al massimo ogni 30 minuti (e alla fine), come copia di riserva. Se Cloudflare non riesce, si salva subito su GitHub e l'app usa quello.
Senza --write e' sempre una prova: stampa un riepilogo e non salva niente.
"""
import argparse
import hashlib
import calendar
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import Counter

UA = "tornei-vgc-bot (sito della community, con link alle fonti)"
API = "https://www.pokedata.ovh/apiv3"
OUT = "vgcstats"
TOP = 256            # squadre complete (strumenti, mosse, nature) per i primi 256
DELAY = 2.0          # secondi tra una richiesta e l'altra
# Regolamento in base alla data di inizio del regionale (DA VERIFICARE: aggiorna le date se serve).
# Quando esce un nuovo regolamento (es. M-D) basta aggiungere una riga in cima.
REG_WINDOWS = [("M-C", "2026-09-01"), ("M-B", "2026-07-01"), ("M-A", "2026-05-25")]
RESULT = {3: "W", 0: "L", 1: "T"}
KNOWN = {"id", "subid", "name", "ability", "item", "badges", "stat alignment", "teratype"}
FORMS = {"Male": "-M", "Female": "-F", "Alolan Form": "-Alola", "Hisuian Form": "-Hisui",
         "Galarian Form": "-Galar", "Paldean Form": "-Paldea", "Paldean Form - Blaze Breed": "-Paldea-Fire",
         "Paldean Form - Aqua Breed": "-Paldea-Water", "Bloodmoon": "-Bloodmoon", "Family of Four": "-Four",
         "Family of Three": "", "Curly Form": "", "Droopy Form": "-Droopy", "Stretchy Form": "-Stretchy",
         "Unremarkable Form": "", "Masterpiece Form": "-Masterpiece"}


class Stop(Exception):
    """Pokedata ci ha chiesto di fermarci: ci fermiamo subito."""


class Budget(Exception):
    pass


used = 0
budget = 3
cut_state = {}         # id regionale -> True se nell'ultimo controllo era in corso la Top 8
mese_pieno = False      # True se nel mese in corso sono gia' iniziati almeno EVENTI_MESE_PIENO tornei
turno_nuovo = False       # True se in questo giro e' comparso un round nuovo (pairings appena pubblicati)
fine_avvisati = set()     # regionali per cui e' gia' comparso l'avviso «finale finita da piu' di un'ora»
avvisati = set()         # regionali per cui e' gia' comparso l'avviso «finito ma ancora vivo»
cut_active = False     # True se almeno un regionale in corso e' nella fase a eliminazione diretta
last_status = {}       # id regionale -> stato letto nell'ultimo controllo (running / finished)
unpushed = False       # True se un salvataggio e' stato fatto ma non ancora pubblicato
LIVE_ATTIVO = False    # True solo nel modo live che salva: serve a non mandare avvisi durante le prove o le raccolte normali
AVVISO_WORKFLOW = "avviso-vincitore-live.yml"
any_changed = False   # True se un giro normale (elenco / auto / singolo regionale) ha salvato qualcosa: poi si aggiorna anche Cloudflare
last_git = None        # momento dell'ultima pubblicazione su GitHub (con Cloudflare attivo si salva su GitHub piu' di rado)
stato_round = {}       # id regionale -> (round attuale, tavoli ancora senza risultato) dell'ultimo controllo
eventi_round = set()   # cosa e' successo in questo controllo: "pairings" (round nuovo), "chiuso" (ultimo tavolo), "top8" (risultato Top 8)
round_aperto = False   # True se in un regionale in corso ci sono tavoli del round attuale ancora senza risultato
cf_usate_mese = None   # pubblicazioni su Cloudflare gia' fatte nel mese (lette da Cloudflare all'inizio, poi contate qui)
cf_mese = ""           # mese (UTC) a cui si riferisce cf_usate_mese
lista_cache = None     # elenco dei regionali di Pokedata riletto al massimo ogni LISTA_OGNI secondi durante la diretta
lista_alle = 0.0
tavoli_nuovi = 0       # tavoli che hanno avuto il risultato dopo l'ultima pubblicazione (risultati parziali in attesa)
tavoli_round = 0       # tavoli del round in corso (il regionale piu' grande, se ce n'e' piu' di uno)


def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def get_json(url):
    """Scarica e legge il JSON (Pokedata a volte mette un avviso PHP prima del JSON: lo ignoriamo)."""
    global used
    if used >= budget:
        raise Budget()
    used += 1
    time.sleep(DELAY)
    try:
        text = fetch_text(url)
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) or e.code >= 500:
            raise Stop("Pokedata ha risposto %s per %s" % (e.code, url))
        raise
    i = text.find("{")
    if i < 0:
        raise Stop("risposta inattesa da Pokedata per %s" % url)
    return json.loads(text[i:])


# ---------- nomi e regolamento ----------

unknown_forms = set()

# Tutte le forme di tutti i Pokemon, prese da Pokemon Showdown (pacchetto @pkmn/dex, 21/11/2026).
# "Pokemon": "forma base|forma 1|forma 2|..." (la forma base, se c'e', e' quella senza suffisso: es. Toxtricity = Amped).
# Per aggiornarla: node -e con @pkmn/dex (Dex.species.all(): baseSpecies, forme, baseForme).
SD_FORME = json.loads(r'''{"Abomasnow":"|Mega","Absol":"|Mega|Mega-Z","Aegislash":"Shield|Blade","Aerodactyl":"|Mega","Aggron":"|Mega","Alakazam":"|Mega","Alcremie":"Vanilla-Cream|Ruby-Cream|Matcha-Cream|Mint-Cream|Lemon-Cream|Ruby-Swirl|Caramel-Swirl|Rainbow-Swirl|Gmax","Altaria":"|Mega","Ampharos":"|Mega","Appletun":"|Gmax","Araquanid":"|Totem","Arcanine":"|Hisui","Arceus":"Normal|Bug|Dark|Dragon|Electric|Fairy|Fighting|Fire|Flying|Ghost|Grass|Ground|Ice|Poison|Psychic|Rock|Steel|Water","Articuno":"|Galar","Audino":"|Mega","Avalugg":"|Hisui","Banette":"|Mega","Barbaracle":"|Mega","Basculegion":"M|F","Basculin":"Red-Striped|Blue-Striped|White-Striped","Baxcalibur":"|Mega","Beedrill":"|Mega","Blastoise":"|Mega|Gmax","Blaziken":"|Mega","Braviary":"|Hisui","Burmy":"Plant|Sandy|Trash","Butterfree":"|Gmax","Calyrex":"|Ice|Shadow","Camerupt":"|Mega","Castform":"|Sunny|Rainy|Snowy","Centiskorch":"|Gmax","Chandelure":"|Mega","Charizard":"|Mega-X|Mega-Y|Gmax","Cherrim":"Overcast|Sunshine","Chesnaught":"|Mega","Chimecho":"|Mega","Cinderace":"|Gmax","Clefable":"|Mega","Coalossal":"|Gmax","Copperajah":"|Gmax","Corsola":"|Galar","Corviknight":"|Gmax","Crabominable":"|Mega","Cramorant":"|Gulping|Gorging","Darkrai":"|Mega","Darmanitan":"Standard|Zen|Galar|Galar-Zen","Darumaka":"|Galar","Decidueye":"|Hisui","Deerling":"Spring|Summer|Autumn|Winter","Delphox":"|Mega","Deoxys":"Normal|Attack|Defense|Speed","Dialga":"|Origin","Diancie":"|Mega","Diglett":"|Alola","Dragalge":"|Mega","Dragonite":"|Mega","Drampa":"|Mega","Drednaw":"|Gmax","Dudunsparce":"Two-Segment|Three-Segment","Dugtrio":"|Alola","Duraludon":"|Gmax","Eelektross":"|Mega","Eevee":"|Starter|Gmax","Eiscue":"Ice|Noice","Electrode":"|Hisui","Emboar":"|Mega","Enamorus":"Incarnate|Therian","Eternatus":"|Eternamax","Excadrill":"|Mega","Exeggutor":"|Alola","Falinks":"|Mega","Farfetch’d":"|Galar","Feraligatr":"|Mega","Flabébé":"Red","Flapple":"|Gmax","Floette":"Red|Eternal|Mega","Florges":"Red","Froslass":"|Mega","Furfrou":"Natural","Gallade":"|Mega","Garbodor":"|Gmax","Garchomp":"|Mega|Mega-Z","Gardevoir":"|Mega","Gastrodon":"West|East","Genesect":"|Douse|Shock|Burn|Chill","Gengar":"|Mega|Gmax","Geodude":"|Alola","Gimmighoul":"Chest|Roaming","Giratina":"Altered|Origin","Glalie":"|Mega","Glimmora":"|Mega","Golem":"|Alola","Golisopod":"|Mega","Golurk":"|Mega","Goodra":"|Hisui","Gourgeist":"Average|Small|Large|Super","Graveler":"|Alola","Greninja":"|Bond|Ash|Mega","Grimer":"|Alola","Grimmsnarl":"|Gmax","Groudon":"|Primal","Growlithe":"|Hisui","Gumshoos":"|Totem","Gyarados":"|Mega","Hatterene":"|Gmax","Hawlucha":"|Mega","Heatran":"|Mega","Heracross":"|Mega","Hoopa":"Confined|Unbound","Houndoom":"|Mega","Indeedee":"M|F","Inteleon":"|Gmax","Kangaskhan":"|Mega","Keldeo":"Ordinary|Resolute","Kingler":"|Gmax","Kommo-o":"|Totem","Kyogre":"|Primal","Kyurem":"|Black|White","Landorus":"Incarnate|Therian","Lapras":"|Gmax","Latias":"|Mega","Latios":"|Mega","Lilligant":"|Hisui","Linoone":"|Galar","Lopunny":"|Mega","Lucario":"|Mega|Mega-Z","Lurantis":"|Totem","Lycanroc":"Midday|Midnight|Dusk","Machamp":"|Gmax","Magearna":"|Original|Mega|Original-Mega","Malamar":"|Mega","Manectric":"|Mega","Marowak":"|Alola|Alola-Totem","Maushold":"Three|Four","Mawile":"|Mega","Medicham":"|Mega","Meganium":"|Mega","Melmetal":"|Gmax","Meloetta":"Aria|Pirouette","Meowstic":"M|F|M-Mega|F-Mega","Meowth":"|Alola|Galar|Gmax","Metagross":"|Mega","Mewtwo":"|Mega-X|Mega-Y","Mimikyu":"Disguised|Busted|Totem|Busted-Totem","Minior":"Red|Orange|Yellow|Green|Blue|Indigo|Violet|Meteor","Moltres":"|Galar","Morpeko":"Full-Belly|Hangry","Mr. Mime":"|Galar","Muk":"|Alola","Necrozma":"|Dusk-Mane|Dawn-Wings|Ultra","Ninetales":"|Alola","Ogerpon":"Teal|Wellspring|Hearthflame|Cornerstone|Teal-Tera|Wellspring-Tera|Hearthflame-Tera|Cornerstone-Tera","Oinkologne":"M|F","Orbeetle":"|Gmax","Oricorio":"Baile|Pom-Pom|Pa'u|Sensu","Palafin":"Zero|Hero","Palkia":"|Origin","Persian":"|Alola","Pichu":"|Spiky-eared","Pidgeot":"|Mega","Pikachu":"|Cosplay|Rock-Star|Belle|Pop-Star|PhD|Libre|Original|Hoenn|Sinnoh|Unova|Kalos|Alola|Partner|Starter|Gmax|World","Pinsir":"|Mega","Pokestar UFO":"|2|PropU2","Poltchageist":"Counterfeit|Artisan","Polteageist":"Phony|Antique","Ponyta":"|Galar","Pumpkaboo":"Average|Small|Large|Super","Pyroar":"|Mega","Qwilfish":"|Hisui","Raichu":"|Alola|Mega-X|Mega-Y","Ramnarok":"Dormant","Rapidash":"|Galar","Raticate":"|Alola|Alola-Totem","Rattata":"|Alola","Rayquaza":"|Mega","Ribombee":"|Totem","Rillaboom":"|Gmax","Rockruff":"Midday|Dusk","Rotom":"|Heat|Wash|Frost|Fan|Mow","Sableye":"|Mega","Salamence":"|Mega","Salazzle":"|Totem","Samurott":"|Hisui","Sandaconda":"|Gmax","Sandshrew":"|Alola","Sandslash":"|Alola","Sawsbuck":"Spring","Sceptile":"|Mega","Scizor":"|Mega","Scolipede":"|Mega","Scovillain":"|Mega","Scrafty":"|Mega","Sharpedo":"|Mega","Shaymin":"Land|Sky","Shellos":"West|East","Silvally":"Normal|Bug|Dark|Dragon|Electric|Fairy|Fighting|Fire|Flying|Ghost|Grass|Ground|Ice|Poison|Psychic|Rock|Steel|Water","Sinistcha":"Unremarkable|Masterpiece","Sinistea":"Phony|Antique","Skarmory":"|Mega","Sliggoo":"|Hisui","Slowbro":"|Mega|Galar","Slowking":"|Galar","Slowpoke":"|Galar","Sneasel":"|Hisui","Snorlax":"|Gmax","Squawkabilly":"Green|Blue|Yellow|White","Staraptor":"|Mega","Starmie":"|Mega","Steelix":"|Mega","Stunfisk":"|Galar","Swampert":"|Mega","Tatsugiri":"Curly|Droopy|Stretchy|Curly-Mega|Droopy-Mega|Stretchy-Mega","Tauros":"|Paldea-Combat|Paldea-Blaze|Paldea-Aqua","Terapagos":"|Terastal|Stellar","Thundurus":"Incarnate|Therian","Togedemaru":"|Totem","Tornadus":"Incarnate|Therian","Toxtricity":"Amped|Low-Key|Gmax|Low-Key-Gmax","Typhlosion":"|Hisui","Tyranitar":"|Mega","Unown":"A","Ursaluna":"|Bloodmoon","Urshifu":"Single-Strike|Rapid-Strike|Gmax|Rapid-Strike-Gmax","Venomicon":"Prologue","Venusaur":"|Mega|Gmax","Victreebel":"|Mega","Vikavolt":"|Totem","Vivillon":"Meadow|Icy Snow|Polar|Tundra|Continental|Garden|Elegant|Modern|Marine|Archipelago|High Plains|Sandstorm|River|Monsoon|Savanna|Sun|Ocean|Jungle|Fancy|Pokeball","Voltorb":"|Hisui","Vulpix":"|Alola","Weezing":"|Galar","Wishiwashi":"Solo|School","Wooper":"|Paldea","Wormadam":"Plant|Sandy|Trash","Xerneas":"Active|Neutral","Yamask":"|Galar","Zacian":"Hero|Crowned","Zamazenta":"Hero|Crowned","Zapdos":"|Galar","Zarude":"|Dada","Zeraora":"|Mega","Zigzagoon":"|Galar","Zoroark":"|Hisui","Zorua":"|Hisui","Zygarde":"50%|10%|Complete|Mega"}''')


def _parti(t):
    return [x for x in re.split(r"[^a-z0-9]+", t.lower()) if x]


def forma_showdown(base, form):
    """Trova la forma di Showdown che corrisponde all'etichetta di Pokedata/RK9: 'Low Key Form' -> 'Low-Key',
    'Wash Rotom' -> 'Wash', 'Eternal Flower' -> 'Eternal', 'Amped Form' -> '' (forma base). None se non la trova."""
    voci = SD_FORME.get(base)
    if not voci:
        return None
    parole = _parti(form)
    meglio, punti = None, 0
    for i, f in enumerate(voci.split("|")):
        if not f:
            continue
        pezzi = _parti(f)
        if pezzi and all(any(w.startswith(p) for w in parole) for p in pezzi):
            if len(pezzi) > punti or (len(pezzi) == punti and meglio is not None and len(f) > len(meglio[1])):
                meglio, punti = (i, f), len(pezzi)
    if meglio is None:
        return None
    return "" if meglio[0] == 0 else "-" + meglio[1]


def showdown_name(raw):
    """'Basculegion [Male]' -> 'Basculegion-M', 'Ninetales [Alolan Form]' -> 'Ninetales-Alola',
    'Toxtricity [Low Key Form]' -> 'Toxtricity-Low-Key' (forme prese da Showdown)."""
    m = re.match(r"^(.*?)\s*\[(.+)\]$", raw.strip())
    if not m:
        return raw.strip()
    base, form = m.group(1), m.group(2)
    if form in FORMS:
        return base + FORMS[form]
    sd = forma_showdown(base, form)
    if sd is not None:
        return base + sd
    unknown_forms.add(raw)
    return base + "-" + form.split()[0]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


# Regolamenti nuovi: la diretta dei VR (repo VGCdatiAK) scrive il primo giorno in cui Victory Road ha giocato con ogni regolamento.
# Cosi' il regolamento «attuale» cambia da solo (es. M-C -> M-D) senza toccare REG_WINDOWS. Se il file non si legge, resta la tabella sopra.
REG_REMOTI = ["https://rakings.github.io/VGCdatiAK/vr/regolamenti.json", "https://raw.githubusercontent.com/rakings/VGCdatiAK/main/vr/regolamenti.json"]


def reg_aggiungi(nuovi):
    """Aggiunge a REG_WINDOWS i regolamenti nuovi visti da Victory Road (quelli gia' scritti a mano restano come sono)."""
    noti = {r for r, _ in REG_WINDOWS}
    for reg, dal in sorted((nuovi or {}).items(), key=lambda x: x[1]):
        if reg not in noti and re.match(r"^M-[A-Z]$", str(reg)) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(dal)):
            REG_WINDOWS.append((reg, dal))
            noti.add(reg)
    REG_WINDOWS.sort(key=lambda x: x[1], reverse=True)


def reg_remoti():
    for url in REG_REMOTI:
        try:
            req = urllib.request.Request(url + "?t=%d" % int(time.time()), headers={"User-Agent": UA, "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read().decode("utf-8"))
            if isinstance(d, dict):
                reg_aggiungi(d)
                return
        except Exception as e:
            print("Regolamenti da Victory Road non letti (%s): %s" % (url.split("/")[2], e))


def reg_attuale():
    """Il regolamento in vigore oggi: l'ultimo iniziato (data <= oggi)."""
    today = time.strftime("%Y-%m-%d", time.gmtime())
    for reg, since in REG_WINDOWS:
        if since <= today:
            return reg
    return None


def reg_of(start):
    for reg, since in REG_WINDOWS:
        if start and start >= since:
            return reg
    return "old"


def person(raw):
    """'Louis Fontvieille [FR]' -> {'name': 'Louis Fontvieille', 'cc': 'FR'}"""
    if not raw:
        return None
    m = re.match(r"^(.*?)\s*\[([A-Za-z]{2,3})\]$", raw.strip())
    return {"name": m.group(1), "cc": m.group(2).upper()} if m else {"name": raw.strip(), "cc": ""}


def city_of(name):
    m = re.match(r"^(?:\d{4} )?(?:(.+?) )?Pok.mon VGC (.*)$", name)
    if not m:
        return name, ""
    return (m.group(1) or m.group(2)), m.group(2)


# ---------- elaborazione di un regionale ----------

def chiave_giocatore(p):
    """Chiave che identifica un giocatore per tutto il torneo: il codice della fonte se c'e' (VR: codice del circuito), altrimenti il nome
    con la nazione (Pokedata). Gli omonimi si distinguono con il nome allenatore e, se serve, con l'ordine (vedi process)."""
    if p.get("pid"):
        return "c:" + str(p["pid"])
    return "n:" + str(p.get("name") or "").strip()


def codici_fissi(raw, ids):
    """Un numero FISSO per ogni giocatore (1, 2, 3, ... nell'ordine in cui compaiono la prima volta), ricordato in ids
    (file ids.json della cartella del torneo). Cosi' classifica, squadre e swiss non cambiano numero a ogni round:
    il file delle squadre resta uguale per tutto il torneo. Ritorna la lista dei codici, nello stesso ordine di raw."""
    chiavi, viste = [], {}
    for p in raw:
        k = chiave_giocatore(p)
        if k.startswith("n:") and sum(1 for q in raw if chiave_giocatore(q) == k) > 1:
            k += "|" + str(p.get("Trainer name") or "")
        viste[k] = viste.get(k, 0) + 1
        chiavi.append(k if viste[k] == 1 else "%s#%d" % (k, viste[k]))
    prossimo = max([v for v in ids.values() if isinstance(v, int)] + [0]) + 1
    out = []
    for k in chiavi:
        if not isinstance(ids.get(k), int):
            ids[k] = prossimo
            prossimo += 1
        out.append(ids[k])
    return out


def process(data, ids=None):
    """Dal JSON di Pokedata a giocatori, squadre e swiss. Con ids (dizionario chiave -> numero, da ids.json) i giocatori hanno
    codici fissi per tutto il torneo; senza, il codice e' la riga della classifica (come prima)."""
    info = data["tournament"]
    block = next((b for b in data["tournament_data"] if b.get("division") == "masters"), None)
    if not block:
        raise ValueError("divisione masters non trovata")
    raw = block["data"]
    swiss_total = (info.get("roundNumbers") or {}).get("masters") or 0
    plain = {}
    pid_of = {}
    fissi = codici_fissi(raw, ids) if ids is not None else None
    for i, p in enumerate(raw):
        pid_of[i] = fissi[i] if fissi else i + 1
    # tavoli: (round, tavolo) -> giocatori (risolve anche gli omonimi)
    tables = {}
    for i, p in enumerate(raw):
        for r, e in (p.get("rounds") or {}).items():
            if e.get("table") is not None:
                tables.setdefault((int(r), e["table"]), []).append(i)
    per_round = Counter()
    for p in raw:
        for r in (p.get("rounds") or {}):
            per_round[int(r)] += 1
    # fase 2 = dove il numero di giocatori crolla (il taglio dopo il primo giorno)
    day1, best = 0, 0.0
    for r in sorted(per_round):
        nxt = per_round.get(r + 1)
        if nxt and per_round[r] > 0:
            drop = 1.0 - nxt / per_round[r]
            if drop > best:
                best, day1 = drop, r
    if best < 0.4:
        day1 = 0
    players, swiss, teams = [], {}, {}
    for i, p in enumerate(raw):
        pid = pid_of[i]
        m = re.match(r"^(.*?)\s*\[([A-Za-z]{2,3})\]$", p["name"])
        name, cc = (m.group(1), m.group(2).upper()) if m else (p["name"], "")
        rec = p.get("record") or {}
        rounds = p.get("rounds") or {}
        played = sorted(int(r) for r in rounds)
        entry = []
        for r in range(1, max(played or [0]) + 1):
            e = rounds.get(str(r))
            if not e:
                entry.append(None)
                continue
            if e.get("table") is None:      # senza avversario: bye (vinta) o sconfitta a tavolino (arrivato tardi / non presentato)
                entry.append("0L" if e.get("result") == 0 else "0B")
                continue
            others = [x for x in tables.get((r, e["table"]), []) if x != i]
            code = RESULT.get(e.get("result"), "?")
            entry.append("%d%s" % (pid_of[others[0]], code) if len(others) == 1 else "-1%s" % code)
        swiss[pid] = entry
        mons = []
        for t in p.get("teamlist") or []:
            nm = showdown_name(t.get("name", ""))
            extra = {k: v for k, v in t.items() if k not in KNOWN and v not in (None, "")}
            if t.get("teratype"):
                extra["Tera Type"] = t["teratype"]
            mons.append({"slug": slug(nm), "name": nm, "item": t.get("item") or "", "ability": t.get("ability") or "",
                         "nature": t.get("stat alignment") or "", "moves": [x for x in (t.get("badges") or []) if x],
                         "extra": extra})
        placing = p.get("placing") or i + 1
        players.append({"tp_id": pid, "name": name, "country": cc, "placement": placing, "wins": rec.get("wins", 0),
                        "losses": rec.get("losses", 0), "ties": rec.get("ties", 0),
                        "day2": 1 if day1 and played and max(played) > day1 else 0,
                        "topcut": 1 if swiss_total and played and max(played) > swiss_total else 0,
                        "team": ",".join(m_["slug"] for m_ in mons), "trainer": p.get("Trainer name")})
        if mons and placing <= TOP:
            teams[str(pid)] = mons
    return info, players, teams, swiss, day1, swiss_total


# ---------- statistiche ----------

def top_pairs(counter, n=None):
    return [[k, v] for k, v in counter.most_common(n)]


def compute(players, teams, names):
    rows = {}
    for p in players:
        slugs = {s for s in (p.get("team") or "").split(",") if s}
        for s in slugs:
            r = rows.setdefault(s, {"count": 0, "wins": 0, "losses": 0, "top256": 0, "day2": 0, "cut": 0, "partners": Counter()})
            r["count"] += 1
            r["wins"] += p["wins"]
            r["losses"] += p["losses"]
            r["top256"] += 1 if p["placement"] <= TOP else 0
            r["day2"] += 1 if p.get("day2") else 0
            r["cut"] += 1 if p.get("topcut") else 0
            for o in slugs:
                if o != s:
                    r["partners"][o] += 1
    det = {}
    for tp, team in teams.items():
        for mon in team:
            d = det.setdefault(mon["slug"], {"sample": 0, "nature": Counter(), "item": Counter(), "ability": Counter(),
                                              "moves": Counter(), "extra": {}, "players": []})
            d["sample"] += 1
            d["players"].append(int(tp))
            for key in ("nature", "item", "ability"):
                if mon[key]:
                    d[key][mon[key]] += 1
            for mv in mon["moves"]:
                d["moves"][mv] += 1
            for label, val in mon["extra"].items():
                d["extra"].setdefault(label, Counter())[str(val)] += 1
    out = []
    for s, r in sorted(rows.items(), key=lambda kv: -kv[1]["count"]):
        d = det.get(s)
        item = {"slug": s, "name": names.get(s) or s.replace("-", " ").title(), "count": r["count"], "wins": r["wins"],
                "losses": r["losses"], "top256": r["top256"], "day2": r["day2"], "cut": r["cut"],
                "partners": top_pairs(r["partners"], 15), "sample": 0}
        if d:
            item.update({"sample": d["sample"], "nature": top_pairs(d["nature"]), "item": top_pairs(d["item"]),
                         "ability": top_pairs(d["ability"]), "moves": top_pairs(d["moves"]),
                         "extra": {k: top_pairs(v) for k, v in d["extra"].items()}, "players": d["players"]})
        out.append(item)
    return out


# ---------- file ----------

def dump(path, obj):
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def dump_stamped(path, obj):
    """Come dump, ma se cambia solo la data "updated" non riscrive il file: cosi' non nasce un salvataggio (e una pubblicazione) inutile."""
    old = load(path, None)
    if isinstance(old, dict) and {k: v for k, v in old.items() if k != "updated"} == {k: v for k, v in obj.items() if k != "updated"}:
        return False
    return dump(path, obj)


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


DATE_MANUALI = "date_manuali.json"  # facoltativo, nella cartella principale: {"id": {"start": "AAAA-MM-GG", "end": "AAAA-MM-GG"}}


def completa_date(events, oggi=None):
    """Se Pokedata non da' la data di un regionale, la si prende (in ordine): dal file date_manuali.json, dai dati gia' salvati,
    oppure, se il regionale e' in corso, dal giorno di oggi (il giorno in cui lo vediamo partire; la fine si aggiorna ogni giorno).
    Senza data il regolamento risulterebbe 'old' e il regionale uscirebbe dai totali del regolamento attuale.
    Se Pokedata la da', non cambia niente."""
    oggi = oggi or time.strftime("%Y-%m-%d", time.gmtime())
    man = load(DATE_MANUALI, {})
    if not isinstance(man, dict):
        man = {}
    for e in events:
        if e["start"]:
            continue
        m = man.get(str(e["id"])) or {}
        if not isinstance(m, dict):
            m = {}
        prec = load(os.path.join(OUT, str(e["id"]), "meta.json"), {})
        start = m.get("start") or prec.get("date") or ""
        if not start and e["status"] == "running":
            start = oggi
        if not start:
            continue
        in_corso = e["status"] == "running" and not m.get("end")
        e["start"] = start
        e["end"] = e["end"] or (oggi if in_corso else (m.get("end") or prec.get("end") or start))
        e["reg"] = reg_of(start)
    return events


def list_events():
    data = get_json(API + "/vg/tournaments/")
    out = []
    for t in data["vg"]["data"]:
        city, kind = city_of(t["name"])
        start = (t.get("date") or {}).get("start") or ""
        out.append({"id": t["id"], "name": t["name"], "city": city, "kind": kind, "start": start,
                    "end": (t.get("date") or {}).get("end") or "", "status": t.get("tournamentStatus"),
                    "players": (t.get("players") or {}).get("masters", 0), "decklists": t.get("decklists", 0),
                    "rounds": (t.get("roundNumbers") or {}).get("masters", 0), "reg": reg_of(start),
                    "winner": (t.get("winners") or {}).get("masters"), "rk9": t.get("rk9link"), "updated": t.get("lastUpdated") or "",
                    "winners": {d: person((t.get("winners") or {}).get(d)) for d in ("masters", "seniors", "juniors")},
                    "players_div": t.get("players") or {}})
    # Pokedata a volte lascia «not started» anche quando il torneo e' gia' partito (es. Latin America 2027: round 2 gia' uscito
    # ma stato fermo). Se la data di inizio e' arrivata e ci sono gia' dei round, il torneo e' in corso: lo seguiamo noi.
    oggi_utc = time.strftime("%Y-%m-%d", time.gmtime())
    for o in out:
        if o["status"] == "not started" and o["rounds"] > 0 and o["start"] and o["start"] <= oggi_utc:
            o["status"] = "running"
            print("Pokedata segna «non iniziato» %s, ma ci sono gia' %d round: lo considero in corso." % (o["name"], o["rounds"]))
    # RK9 (fonte originale) pubblica i round prima di Pokedata: se oggi e' un giorno del torneo e su RK9 c'e' gia' il round 1
    # dei Masters, il torneo e' in corso anche se Pokedata dice ancora «non iniziato» (una sola richiesta a RK9, solo quel giorno).
    for o in out:
        if o["status"] == "not started" and o["start"] and o["start"] <= oggi_utc <= (o["end"] or o["start"]) and rk9_partito(o.get("rk9")):
            o["status"] = "running"
            print("RK9 ha gia' il round 1 di %s (Pokedata dice ancora «non iniziato»): lo considero in corso." % o["name"])
    completa_date(out)
    vecchi_in_corso(out)
    gia_completi(out)
    out.sort(key=lambda e: e["start"], reverse=True)
    return out


def gia_completi(events, t=None):
    """Pokedata puo' lasciare «running» per giorni un torneo gia' finito (Stoccarda 2027: finale alle 18:33 del 29 novembre,
    il 1 dicembre era ancora «in corso»). Se nei NOSTRI dati il torneo e' completo e la finale della Top 8 e' finita da piu'
    di FINALE_ORE, e' finito, qualunque cosa dica Pokedata. I tornei tenuti in corso a mano (forza_live.txt) non si toccano."""
    t = time.time() if t is None else t
    forzati = eventi_forzati()
    for e in events:
        if e.get("status") != "running" or str(e["id"]) in forzati:
            continue
        meta = load(os.path.join(OUT, str(e["id"]), "meta.json"), {})
        if meta.get("complete") and meta.get("finale_alle") and t - meta["finale_alle"] >= FINALE_ORE * 3600:
            print("%s: Pokedata lo segna ancora in corso, ma la finale della Top 8 e' finita e i dati sono completi: finito." % e["name"])
            e["status"] = "finished"
    return events


GIORNI_IN_CORSO = 4    # un regionale finito da piu' di 4 giorni non puo' essere «in corso», anche se Pokedata lo segna cosi'


def vecchi_in_corso(events, oggi=None):
    """Pokedata a volte aggiunge tornei vecchi con lo stato «running» mai aggiornato (es. San Juan del 7 marzo 2026, comparso
    il 18 novembre 2026): nel sito risultavano «In corso». Se la data di fine (o d'inizio) e' piu' vecchia di GIORNI_IN_CORSO
    giorni, il torneo si considera finito. I regionali tenuti in corso a mano (forza_live.txt) restano in corso: li gestisce live_cycle."""
    oggi = oggi or time.strftime("%Y-%m-%d", time.gmtime())
    lim = time.strftime("%Y-%m-%d", time.gmtime(time.mktime(time.strptime(oggi, "%Y-%m-%d")) - GIORNI_IN_CORSO * 86400))
    for e in events:
        fine = (e.get("end") or e.get("start") or "")[:10]
        if e.get("status") == "running" and fine and fine < lim:
            print("%s: Pokedata lo segna in corso, ma e' del %s: lo considero finito." % (e["name"], fine))
            e["status"] = "finished"
    return events


def current_reg(events):
    attuale = reg_attuale()
    if attuale:
        return attuale
    today = time.strftime("%Y-%m-%d", time.gmtime())
    for e in events:                       # il piu' recente gia' iniziato: decide il regolamento "attuale"
        if e["start"] and e["start"] <= today:
            return e["reg"]
    return events[0]["reg"] if events else None


def save_winners(events):
    """Vincitori di ogni regionale (3 divisioni) con gli italiani in evidenza. Fonte: Pokedata."""
    out = []
    for e in events:
        if e["status"] != "finished":
            continue
        w = e.get("winners") or {}
        it = [{"div": d, "name": p["name"]} for d, p in w.items() if p and p["cc"] == "IT"]
        top = load(os.path.join(OUT, e["id"], "italiani.json"), [])
        out.append({"id": e["id"], "city": e["city"], "kind": e["kind"], "start": e["start"], "reg": e["reg"],
                    "players": e["players"], "winners": w, "italian_winners": it, "italians_top": top})
    return dump_stamped(os.path.join(OUT, "vincitori.json"), {"source": "Pokedata", "source_url": "https://www.pokedata.ovh",
                                                              "updated": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "events": out})


def save_index(events):
    """Elenco di tutti i regionali + regolamento attuale (si aggiorna da solo quando ne parte uno nuovo)."""
    done = {e["id"] for e in events if load(os.path.join(OUT, e["id"], "meta.json"), {}).get("players")}
    for e in events:
        e["collected"] = e["id"] in done
    a = dump_stamped(os.path.join(OUT, "index.json"), {"current": current_reg(events), "updated": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
                                                         "source": "Pokedata", "events": [{k: v for k, v in e.items() if k not in ("winners", "players_div", "updated", "forzato", "fine_forzata")} for e in events]})
    return save_winners(events) or a


def cut_phase(swiss):
    """Top 8 in corso? Nei turni a eliminazione diretta restano in gara 8 giocatori (quarti), poi 4 (semifinali), poi 2 (finale):
    si riconosce contando quanti giocatori hanno almeno N turni. Durante la swiss i numeri sono molto piu' alti."""
    if not swiss:
        return False
    R = max((len(v) for v in swiss.values()), default=0)
    if R < 3:
        return False

    def cnt(r):
        return sum(1 for v in swiss.values() if len(v) >= r)
    n = cnt(R)
    if n == 8:
        return True
    if n == 4:
        return cnt(R - 1) == 8
    if n == 2:
        return cnt(R - 1) == 4 and cnt(R - 2) == 8
    return False


def finale_decisa(swiss):
    """True se la Top 8 e' arrivata alla finale (2 giocatori in gara) e il risultato e' scritto: uno W e uno L."""
    if not swiss or not cut_phase(swiss):
        return False
    R = max((len(v) for v in swiss.values()), default=0)
    fin = [v[-1] for v in swiss.values() if len(v) >= R]
    if len(fin) != 2 or any(not x for x in fin):
        return False
    return sorted(x[-1] for x in fin) == ["L", "W"]


def esito_finale(players, swiss):
    """Dal tabellone della Top 8 (finale decisa): vincitore, finalista e i due perdenti in semifinale, ognuno come {'name', 'cc'}.
    Ritorna None se il tabellone non e' chiaro (meglio nessun avviso che un avviso sbagliato)."""
    if not swiss or not finale_decisa(swiss):
        return None
    byid = {str(p["tp_id"]): p for p in players}
    R = max(len(v) for v in swiss.values())

    def ultimi(n, esito):
        return [str(k) for k, v in swiss.items() if len(v) == n and v and v[-1] and v[-1][-1] == esito]

    def persona(k):
        p = byid.get(k)
        return {"name": str(p["name"]).strip(), "cc": (p.get("country") or "").strip()} if p and str(p.get("name") or "").strip() else None
    w, f, s = ultimi(R, "W"), ultimi(R, "L"), ultimi(R - 1, "L")
    if len(w) != 1 or len(f) != 1 or len(s) != 2:
        return None
    v, fi, se = persona(w[0]), persona(f[0]), [persona(k) for k in s]
    if not v or not fi or not all(se):
        return None
    return {"v": v, "f": fi, "s": se}


AVVISO_DAY_WORKFLOW = "avviso-inizio-day.yml"   # avviso «Iniziato il Day 1 / Day 2» (canale Regionali)


def nome_torneo(ev):
    """«Regionale di Atlanta», «Internazionale di Londra», «Special Event di Lisbona»... per il testo dell'avviso."""
    k, c = str(ev.get("kind") or "").lower(), ev.get("city") or ev.get("name") or ""
    t = "Internazionale" if "international" in k else "Special Event" if "special" in k else "Mondiale" if "world" in k else "Regionale"
    return "%s di %s" % (t, c) if c else t


def avvisa_giorno(ev, old, rounds, day1):
    """Inizio del Day 1 (escono gli abbinamenti del round 1) e del Day 2 (primo round della fase 2): lancia il flusso che manda l'avviso.
    Se la diretta trova il torneo gia' avanti non manda niente (sarebbe in ritardo). Non deve MAI bloccare la diretta.
    Il flusso non manda mai due volte lo stesso avviso (stato in notify_day_state.json)."""
    try:
        g = 1 if (1 <= rounds <= 2 and not old.get("rounds")) else 2 if (day1 and not old.get("day1_rounds") and rounds <= day1 + 2) else 0
        if not g:
            return False
        args = ["gh", "workflow", "run", AVVISO_DAY_WORKFLOW, "-f", "tipo=reg", "-f", "id=%s" % ev["id"],
                "-f", "nome=%s" % nome_torneo(ev), "-f", "giorno=%d" % g, "-f", "data=%s" % (ev.get("start") or "")]
        p = subprocess.run(args, capture_output=True, text=True, timeout=90)
        if p.returncode == 0:
            print("Inizio Day %d di %s: avviso lanciato." % (g, ev.get("city")))
            return True
        print("Inizio Day %d: l'avviso non e' partito (%s)." % (g, (p.stderr or p.stdout or "").strip()[:160]))
    except Exception as ex:
        print("Inizio Day: l'avviso non e' partito (%s)." % str(ex)[:160])
    return False


def avvisa_finale(ev, players, swiss):
    """Appena la finale della Top 8 e' decisa: lancia il lavoro che manda l'avviso «Vincitore Regionale» (canale winner).
    Non deve MAI bloccare o rompere la diretta: ogni problema si scrive e basta (l'avviso di Limitless resta il piano B)."""
    try:
        r = esito_finale(players, swiss)
        if not r:
            print("Finale decisa, ma il tabellone non e' chiaro: nessun avviso immediato (resta quello da Limitless).")
            return False

        def nc(x):
            return "%s|%s" % (x["name"].replace("|", " ").replace(";", " "), x["cc"].replace("|", " ").replace(";", " "))
        args = ["gh", "workflow", "run", AVVISO_WORKFLOW, "-f", "id=%s" % ev["id"], "-f", "citta=%s" % (ev.get("city") or ""),
                "-f", "fine=%s" % (ev.get("end") or ev.get("start") or ""), "-f", "vincitore=%s" % nc(r["v"]),
                "-f", "finalista=%s" % nc(r["f"]), "-f", "semifinali=%s" % ";".join(nc(x) for x in r["s"])]
        p = subprocess.run(args, capture_output=True, text=True, timeout=90)
        if p.returncode == 0:
            print("Finale decisa: avviso del vincitore (%s) lanciato." % r["v"]["name"])
            return True
        print("Finale decisa, ma l'avviso immediato non e' partito (%s): resta quello da Limitless." % ((p.stderr or p.stdout or "").strip()[:160]))
    except Exception as ex:
        print("Finale decisa, ma l'avviso immediato non e' partito (%s): resta quello da Limitless." % str(ex)[:160])
    return False


# ---------- RK9 come fonte PRINCIPALE di abbinamenti, risultati e classifica (dal 28/11/2026) ----------
# RK9 e' la fonte originale (Pokedata copia da li'): durante la diretta e' piu' aggiornata. Pokedata resta per le squadre
# e come RISERVA AUTOMATICA: se RK9 non risponde, ci blocca o da' dati strani, questo giro usa solo Pokedata (come prima).
# INTERRUTTORE: RK9_ATTIVO = False -> si torna subito a solo Pokedata, senza toccare altro.
RK9_ATTIVO = True
RK9_URL = "https://rk9.gg/pairings/"
RK9_UA = "rAKings VGC bot (+https://rakings.github.io/VGCrAKings/)"
RK9_DELAY = 2.0          # secondi tra due richieste a RK9 (ritmo tranquillo)
RK9_PAUSA = 15 * 60      # dopo un errore di RK9 si usa solo Pokedata per 15 minuti, poi si riprova
RK9_MIN_GIOCATORI = 0.9  # RK9 deve avere almeno il 90% dei giocatori di Pokedata
RK9_MIN_ABBINATI = 0.97  # almeno il 97% dei giocatori di Pokedata deve ritrovarsi su RK9
RK9_MAX_DIVERSI = 0.03   # al massimo il 3% di risultati gia' chiusi diversi tra RK9 e Pokedata
rk9_round_chiusi = {}    # codice RK9 -> {round: partite} dei round gia' completi (non cambiano piu': non si riscaricano)
rk9_ultimo_round = {}    # codice RK9 -> ultimo round visto (se torna indietro i dati sono strani)
rk9_pausa_fino = {}      # codice RK9 -> momento fino a cui si salta RK9 dopo un errore
rk9_usato = {}           # id regionale -> True se l'ultimo giro ha usato RK9


def rk9_get(url):
    time.sleep(RK9_DELAY)
    req = urllib.request.Request(url, headers={"User-Agent": RK9_UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def rk9_testo(h):
    t = re.sub(r"<br\s*/?>", " ", h or "")
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"').replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", t).strip()


def rk9_esatto(nome):
    """Nome esatto (solo spazi sistemati): distingue anche omonimi che differiscono per maiuscole («Ricardo gomes» / «Ricardo Gomes»)."""
    return re.sub(r"\s+", " ", nome or "").strip()


def rk9_chiave(nome):
    """«Théotime  Massaut [FR]» -> «theotime massaut|FR»: per ritrovare lo stesso giocatore su RK9 e Pokedata se il nome esatto non c'e'."""
    import unicodedata
    m = re.match(r"^(.*?)\s*\[([A-Za-z]{2,3})\]\s*$", nome or "")
    n, cc = (m.group(1), m.group(2).upper()) if m else (nome or "", "")
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", n)) + "|" + cc


def rk9_partite(html, pod):
    """Partite di una pagina (o di un pezzo) di RK9 per la divisione pod: {round: [(g1, esito1, tavolo, g2, esito2, record1, record2)]}.
    Esito: 3 vinta, 0 persa, 1 pari, -1 ancora da giocare. Bye: g2 vuoto e tavolo None."""
    celle = re.findall(r'<div id="cell-(\d+)-(\d+)-(\d+)-([123])" class="([^"]*)"\s*>(.*?)</div>', html, re.S)
    out, cur = {}, None
    for p, r, t, col, cls, inner in celle:
        if int(p) != pod:
            continue
        r = int(r)
        if col == "1":
            cur = {"r": r, "t": int(t)}
            out.setdefault(r, []).append(cur)
        if cur is None:
            continue
        if col in "12":
            nome = rk9_testo((re.search(r'<span class="name">(.*?)</span>', inner, re.S) or [None, ""])[1]) if "name" in inner else ""
            rec = re.search(r'data-wins="(\d+)" data-losses="(\d+)" data-ties="(\d+)"', inner) or re.search(r"\((\d+)-(\d+)-(\d+)\)", inner)
            c = cls.split()
            esito = 3 if "winner" in c else 0 if "loser" in c else 1 if ("tie" in c or "draw" in c) else -1
            cur["n" + col], cur["e" + col] = nome, esito
            cur["rec" + col] = tuple(int(x) for x in rec.groups()) if rec else None
    partite = {}
    for r, lista in out.items():
        partite[r] = [(m.get("n1", ""), m.get("e1", -1), m["t"] or None, m.get("n2", ""), m.get("e2", -1), m.get("rec1"), m.get("rec2"))
                      for m in lista if m.get("n1") or m.get("n2")]
    return partite


def rk9_leggi(codice):
    """Legge da RK9 tutti i round e la classifica dei Masters. Una richiesta per la pagina principale (round in corso e classifica)
    piu' una per ogni round vecchio non ancora in memoria (solo la prima volta)."""
    html = rk9_get(RK9_URL + codice)
    m = re.search(r'id="P(\d)-tab"[^>]*>\s*Masters', html)
    pod = int(m.group(1)) if m else (2 if 'id="P2"' in html else max([int(x) for x in re.findall(r'id="P(\d)"', html)] or [0]))
    R = max([int(x) for x in re.findall(r'id="P%dR(\d+)-tab"' % pod, html)] or [0])
    if not R:
        raise ValueError("RK9: nessun round dei Masters")
    in_pagina = rk9_partite(html, pod)
    chiusi = rk9_round_chiusi.setdefault(codice, {})
    rounds = {}
    for r in range(1, R + 1):
        if r in chiusi:
            rounds[r] = chiusi[r]
            continue
        lista = in_pagina.get(r)
        if lista is None:
            lista = rk9_partite(rk9_get("%s%s?pod=%d&rnd=%d" % (RK9_URL, codice, pod, r)), pod).get(r, [])
        rounds[r] = lista
        if r < R and lista and all(x[1] != -1 and (not x[3] or x[4] != -1) for x in lista):
            chiusi[r] = lista
    posto = {}
    s = re.search(r'id="P%d-standings"[^>]*>(.*?)</div>' % pod, html, re.S)
    if s:
        for n, nome in re.findall(r"(\d+)\.\s*([^<]+?)\s*<br", s.group(1)):
            posto.setdefault(rk9_esatto(rk9_testo(nome)), int(n))
    return R, rounds, posto


def rk9_codice(c):
    c = str(c or "").strip().rstrip("/").split("/")[-1]
    return c if re.match(r"^[A-Za-z0-9-]{8,40}$", c) else ""


def rk9_partito(codice):
    """True se su RK9 c'e' gia' almeno il round 1 dei Masters (usato solo il giorno del torneo, se Pokedata non lo segna in corso)."""
    codice = rk9_codice(codice)
    if not RK9_ATTIVO or not codice or rk9_pausa_fino.get(codice, 0) > time.time():
        return False
    try:
        html = rk9_get(RK9_URL + codice)
    except Exception as e:
        print("RK9 non letto per sapere se %s e' partito: %s" % (codice, e))
        rk9_pausa_fino[codice] = time.time() + RK9_PAUSA
        return False
    m = re.search(r'id="P(\d)-tab"[^>]*>\s*Masters', html)
    return bool(m and re.search(r'id="P%sR1-tab"' % m.group(1), html))


def rk9_scheletro(ev, data):
    """Quando Pokedata non ha ancora i dati del torneo (inizio del Day 1): struttura vuota da riempire solo con RK9 (senza squadre)."""
    info = (data or {}).get("tournament") if isinstance(data, dict) else None
    info = dict(info) if isinstance(info, dict) else {}
    info.setdefault("name", ev.get("name"))
    info.setdefault("date", {"start": ev.get("start"), "end": ev.get("end")})
    info.setdefault("roundNumbers", {"masters": ev.get("rounds") or 0})
    info["tournamentStatus"] = info.get("tournamentStatus") or "running"
    return {"tournament": info, "tournament_data": [{"division": "masters", "data": []}]}


def rk9_record(g):
    """Record del giocatore: quello scritto da RK9 nell'ultimo round giocato (tiene conto anche di penalita' e ritiri);
    se manca, contato dai risultati dei round."""
    if g.get("rec"):
        w, l, t = g["rec"]
        return {"wins": w, "losses": l, "ties": t}
    es = [x["result"] for x in g["rounds"].values()]
    return {"wins": es.count(3), "losses": es.count(0), "ties": es.count(1)}


def rk9_sovrapponi(data, ev):
    """Protezione: qualunque errore imprevisto nella parte RK9 lascia i dati di Pokedata intatti (lavora su una copia)."""
    import copy
    try:
        return _rk9_sovrapponi(copy.deepcopy(data), ev)
    except Exception as e:
        print("RK9 non usato per %s (errore imprevisto: %s): resto su Pokedata." % (ev.get("name"), e))
        rk9_usato[ev.get("id")] = False
        return data, False


def _rk9_sovrapponi(data, ev):
    """Mette i dati di RK9 (abbinamenti, risultati, classifica) al posto di quelli di Pokedata, tenendo le squadre di Pokedata.
    Ritorna (data, True) se ha usato RK9, (data, False) se ha lasciato Pokedata (RK9 spento, assente, bloccato o strano)."""
    tid = ev.get("id")
    rk9_usato[tid] = False
    codice = rk9_codice(ev.get("rk9"))
    if not RK9_ATTIVO or not codice:
        return data, False
    if rk9_pausa_fino.get(codice, 0) > time.time():
        return data, False
    block = next((b for b in data.get("tournament_data") or [] if b.get("division") == "masters"), None)
    if block is None:
        return data, False
    if not isinstance(block.get("data"), list):
        block["data"] = []
    raw = block["data"]       # stessa lista del blocco: i giocatori aggiunti da RK9 finiscono nei dati

    def riserva(motivo, pausa=False):
        print("RK9 non usato per %s (%s): resto su Pokedata." % (ev.get("name"), motivo))
        if pausa:
            rk9_pausa_fino[codice] = time.time() + RK9_PAUSA
        return data, False

    try:
        R, rounds, posto = rk9_leggi(codice)
    except urllib.error.HTTPError as e:
        return riserva("RK9 ha risposto %s" % e.code, True)
    except Exception as e:
        return riserva("errore: %s" % e, True)
    # giocatori di RK9 con i loro round
    gioc, doppi = {}, set()
    for r, lista in rounds.items():
        visti = Counter(rk9_esatto(n) for m in lista for n in (m[0], m[3]) if n)
        doppi |= {n for n, c in visti.items() if c > 1}   # stesso nome esatto due volte nello stesso round: sono due persone diverse
        for n1, e1, t, n2, e2, rec1, rec2 in lista:
            for n, e, avv, rec in ((n1, e1, n2, rec1), (n2, e2, n1, rec2)):
                if not n:
                    continue
                g = gioc.setdefault(rk9_esatto(n), {"name": n, "rounds": {}, "rec": None, "ultimo": 0})
                g["rounds"][str(r)] = {"name": re.sub(r"\s*\[[A-Za-z]{2,3}\]\s*$", "", avv) if avv else None,
                                       "result": e if avv else (e if e in (0, 3) else 3), "table": t if avv else None}
                g.setdefault("recr", {})[r] = rec
                if r >= g["ultimo"]:
                    g["ultimo"], g["rec"] = r, rec
    # senza avversario non e' sempre un bye: chi arriva tardi o non si presenta ha una sconfitta a tavolino (RK9: record 0-1-0).
    # Si guarda come cambia il record rispetto al round prima: vittoria in piu' = bye (3), sconfitta in piu' = persa (0).
    for g in gioc.values():
        for rs, x in g["rounds"].items():
            if x["name"]:
                continue
            r = int(rs)
            ora, prima = g["recr"].get(r), g["recr"].get(r - 1) if r > 1 else (0, 0, 0)
            if ora and prima:
                if ora[1] > prima[1] and ora[0] == prima[0]:
                    x["result"] = 0
                elif ora[0] > prima[0]:
                    x["result"] = 3
    # controlli: se qualcosa non torna si resta su Pokedata
    pd_max = max([max([int(k) for k in (p.get("rounds") or {})] or [0]) for p in raw] or [0])
    if rk9_ultimo_round.get(codice, 0) > R:
        return riserva("il round e' tornato indietro (%d -> %d)" % (rk9_ultimo_round[codice], R))
    if R < pd_max:
        return riserva("RK9 e' al round %d, Pokedata al %d" % (R, pd_max))
    if raw and len(gioc) < RK9_MIN_GIOCATORI * len(raw):
        return riserva("pochi giocatori su RK9 (%d contro %d)" % (len(gioc), len(raw)))
    norm = {}
    for k in gioc:
        norm.setdefault(rk9_chiave(k), []).append(k)
    if doppi:
        print("RK9: nomi uguali in %s (%s): per loro restano i dati di Pokedata." % (ev.get("name"), ", ".join(sorted(doppi))[:200]))

    def trova(nome):   # prima il nome esatto, poi quello senza accenti e maiuscole se e' uno solo
        e = rk9_esatto(nome)
        if e in doppi:
            return None      # omonimi su RK9: i loro round si mischierebbero, si tengono quelli di Pokedata
        if e in gioc:
            return e
        c = norm.get(rk9_chiave(nome)) or []
        return c[0] if len(c) == 1 and c[0] not in doppi else None
    chiavi = [trova(p.get("name")) for p in raw]
    abbinati = sum(1 for k in chiavi if k)
    if raw and abbinati < RK9_MIN_ABBINATI * len(raw):
        return riserva("solo %d giocatori su %d ritrovati su RK9" % (abbinati, len(raw)))
    tot = diversi = 0
    for p, k in zip(raw, chiavi):
        g = gioc.get(k)
        if not g:
            continue
        for r, e in (p.get("rounds") or {}).items():
            x = g["rounds"].get(r)
            if x and e.get("result") in (0, 1, 3) and x["result"] in (0, 1, 3):
                tot += 1
                diversi += e["result"] != x["result"]
    if tot and diversi > RK9_MAX_DIVERSI * tot:
        return riserva("%d risultati su %d diversi da Pokedata" % (diversi, tot))
    # tutto a posto: abbinamenti, risultati e classifica da RK9
    for p, k in zip(raw, chiavi):
        g = gioc.get(k)
        if not g:
            continue
        p["rounds"] = g["rounds"]
        p["record"] = rk9_record(g)
        if k in posto:
            p["placing"] = posto[k]
    nuovi = [k for k in gioc if k not in set(chiavi) and k not in doppi]
    for k in nuovi:   # iscritti che Pokedata non ha ancora: senza squadra
        g = gioc[k]
        raw.append({"name": g["name"], "placing": posto.get(k, len(raw) + 1), "rounds": g["rounds"], "teamlist": [], "record": rk9_record(g)})
    rk9_ultimo_round[codice] = R
    rk9_usato[tid] = True
    print("RK9 usato per %s: round %d, %d giocatori (%d nuovi rispetto a Pokedata)." % (ev.get("name"), R, len(gioc), len(nuovi)))
    return data, True


def collect(ev, write):
    tid = ev["id"]
    errore_pd = None
    try:
        data = get_json("%s/vg/id/%s/division/masters" % (API, tid))
    except (Stop, Budget):
        raise
    except Exception as e:          # es. Pokedata non ha ancora i dati del torneo (risponde con un errore PHP)
        errore_pd, data = e, None
    vuoto = not data or not next((b.get("data") for b in (data.get("tournament_data") or []) if b.get("division") == "masters"), None)
    if vuoto and RK9_ATTIVO and rk9_codice(ev.get("rk9")):
        print("Pokedata non ha ancora i dati di %s: provo solo con RK9 (abbinamenti e risultati, squadre quando arrivano)." % ev.get("name"))
        data = rk9_scheletro(ev, data)
    elif errore_pd is not None:
        raise errore_pd
    data, da_rk9 = rk9_sovrapponi(data, ev)
    if vuoto and not da_rk9:
        if errore_pd is not None:
            raise errore_pd
        raise ValueError("nessun dato da Pokedata ne' da RK9 per %s" % ev.get("name"))
    ids_path = os.path.join(OUT, str(tid), "ids.json")
    ids = load(ids_path, {})
    ids = ids if isinstance(ids, dict) else {}
    info, players, teams, swiss, day1, swiss_total = process(data, ids)
    names = {m["slug"]: m["name"] for t in teams.values() for m in t}
    for p in players:
        for s in (p["team"] or "").split(","):
            names.setdefault(s, s.replace("-", " ").title())
    stats = compute(players, teams, names)
    status = info.get("tournamentStatus")
    if ev.get("fine_forzata"):
        status = "finished"
    elif ev.get("forzato") and status == "finished":
        status = "running"
    elif status == "not started" and ev.get("status") == "running":   # vedi list_events: partito anche se Pokedata non lo dice
        status = "running"
    elif status == "finished" and ev.get("status") == "running" and \
            time.strftime("%Y-%m-%d", time.gmtime()) <= fine_con_margine(ev):
        status = "running"   # l'elenco lo da' in corso ma la pagina del torneo dice «finito» (fine giornata dei tornei di piu' giorni)
    last_status[tid] = status
    cut_state[tid] = cut_phase(swiss)
    cut = sum(p["topcut"] for p in players)
    day2 = sum(p["day2"] for p in players)
    print("\n%s - %s - %s - %d giocatori, %d round" % (ev["name"], info.get("date", {}).get("start"), status, len(players), swiss_total))
    print("Squadre: %d (Top %d) - fase 2 stimata: %d (dopo il round %d) - top cut trovati: %d" % (len(teams), TOP, day2, day1, cut))
    print("%-18s %6s %7s %7s %6s %4s" % ("Pokemon", "Usati", "Vitt.%", "Top256", "Fase2", "Cut"))
    for s in stats[:10]:
        tot = s["wins"] + s["losses"]
        print("%-18s %6d %6.2f%% %7d %6d %4d" % (s["name"][:18], s["count"], 100.0 * s["wins"] / tot if tot else 0, s["top256"], s["day2"], s["cut"]))
    if unknown_forms:
        print("Forme non riconosciute (controlla il paste): %s" % ", ".join(sorted(unknown_forms)))
    unres = sum(1 for e in swiss.values() for x in e if x and x.startswith("-1"))
    print("Scontri senza avversario risolto: %d" % unres)
    ev_round = classifica_round(tid, swiss, cut_state[tid])
    if ev_round:
        eventi_round.update(ev_round)
        print("Round: %s" % ", ".join(sorted(ev_round)))
    if not write:
        return False
    folder = os.path.join(OUT, tid)
    old = load(os.path.join(folder, "meta.json"), {})
    finale_alle = (old.get("finale_alle") or int(time.time())) if finale_decisa(swiss) else None
    global turno_nuovo
    if old.get("rounds") and swiss_total > old["rounds"]:
        turno_nuovo = True
    # REGOLA FISSA: un torneo non si chiude mai prima della finale della Top 8, qualunque cosa dica Pokedata
    # (elenco o pagina del torneo). Unica eccezione: passata la data di fine + 1 giorno (finale mai vista).
    if status == "finished" and not finale_alle and not ev.get("fine_forzata") and \
            time.strftime("%Y-%m-%d", time.gmtime()) <= fine_con_margine(ev):
        status = "running"
        last_status[tid] = status
    meta = {"id": tid, "name": ev["name"], "city": ev["city"], "date": ev["start"], "end": ev["end"], "reg": ev["reg"],
            "players": len(players), "rounds": swiss_total, "status": status, "complete": status == "finished", "finale_alle": finale_alle,
            "teams": len(teams), "top": TOP, "day1_rounds": day1, "day2_players": day2, "cut_players": cut, "source": "RK9 (abbinamenti e classifica) + Pokedata (squadre)" if da_rk9 else "Pokedata (apiv3), dati RK9",
            "players_fields": ["id", "name", "country", "placement", "wins", "losses", "day2", "cut", "team"],
            "swiss": "per giocatore, una voce per round: id avversario + esito (W vinta, L persa, T pari, B bye; 0L sconfitta a tavolino; -1 = avversario non risolto)",
            "updated": time.strftime("%Y-%m-%d %H:%M", time.gmtime())}
    pl = [[p["tp_id"], p["name"], p["country"], p["placement"], p["wins"], p["losses"], p["day2"], p["topcut"], p["team"]]
          for p in sorted(players, key=lambda x: x["placement"])]
    tm = {k: [[m["slug"], m["name"], m["item"], m["ability"], m["nature"], m["moves"], m["extra"]] for m in teams[k]]
          for k in sorted(teams, key=lambda x: int(x) if str(x).isdigit() else 0)}   # ordine fisso (per codice): il file non cambia se cambia solo la classifica
    # impronta delle squadre: l'app, durante la diretta, riscarica teams.json SOLO se l'impronta e' cambiata
    meta["tv"] = hashlib.sha1(json.dumps(tm, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
    meta["ids"] = "fissi"
    ita = [[p["placement"], p["name"], p["wins"], p["losses"]] for p in sorted(players, key=lambda x: x["placement"])
           if p["country"] == "IT" and p["placement"] <= 32]
    ch = [dump(os.path.join(folder, "italiani.json"), ita), dump(os.path.join(folder, "players.json"), pl),
          dump(os.path.join(folder, "pokemon.json"), stats), dump(os.path.join(folder, "teams.json"), tm),
          dump(os.path.join(folder, "swiss.json"), {"rounds": swiss_total, "p": {str(k): v for k, v in swiss.items()}}),
          dump(ids_path, ids)]
    # "updated" cambia SOLO se e' cambiato qualcosa in qualsiasi file di questo regionale: l'app controlla solo meta.json
    # (un file minuscolo) e ricarica il resto soltanto quando questa data cambia. Cosi' con tanta gente il carico resta basso.
    if not any(ch) and {k: v for k, v in old.items() if k != "updated"} == {k: v for k, v in meta.items() if k != "updated"}:
        meta["updated"] = old.get("updated", meta["updated"])
    ch.append(dump(os.path.join(folder, "meta.json"), meta))
    print("File salvati in %s/ (%s)" % (folder, "cambiati" if any(ch) else "nessuna modifica"))
    if LIVE_ATTIVO and finale_alle and not old.get("finale_alle"):   # la finale e' appena stata decisa: una sola volta
        avvisa_finale(ev, players, swiss)
    if LIVE_ATTIVO and status == "running":
        avvisa_giorno(ev, old, swiss_total, day1)
    return any(ch)

# ---------- eventi del round (per pubblicare subito i momenti importanti) ----------

def round_attuale(swiss):
    """(numero del round attuale, tavoli del round ancora senza risultato). Un risultato mancante finisce con «?» (Pokedata -1)."""
    R = max((len(v) for v in swiss.values()), default=0)
    if not R:
        return 0, 0
    attesa = sum(1 for v in swiss.values() if len(v) >= R and v[R - 1] and str(v[R - 1]).endswith("?"))
    return R, attesa


def classifica_round(tid, swiss, top8):
    """Confronta con il controllo precedente: «pairings» se e' comparso un round nuovo, «chiuso» se l'ultimo tavolo del round
    ha appena avuto il risultato, «top8» se nella Top 8 e' arrivato un risultato. Aggiorna anche round_aperto."""
    global round_aperto, tavoli_nuovi, tavoli_round
    R, attesa = round_attuale(swiss)
    prima = stato_round.get(tid)
    stato_round[tid] = (R, attesa)
    if attesa:
        round_aperto = True
        tavoli_round = max(tavoli_round, sum(1 for v in swiss.values() if len(v) >= R) // 2)
    if not prima or not R:
        return set()
    out = set()
    if R > prima[0]:
        out.add("pairings" if attesa else "chiuso")
    elif R == prima[0] and prima[1] > 0 and attesa < prima[1]:
        tavoli_nuovi += (prima[1] - attesa + 1) // 2     # ogni tavolo conta due giocatori
        if attesa == 0:
            out.add("chiuso")
        elif top8:
            out.add("top8")
    return out


# ---------- pubblicazioni di Cloudflare: quante ne restano nel mese ----------
CF_LIMITE_MESE = 500        # piano gratuito di Cloudflare Pages: 500 pubblicazioni al mese
CF_RISERVA = 50             # mai usate dalla diretta: margine per regionali aggiunti tardi da Pokedata e per gli altri giri
FISSE_PER_REGIONALE = 40    # pubblicazioni «immediate» di un regionale tipo: pairings + chiusura di ~16 round, Top 8
PARZIALI_MAX = 20 * 60      # mai piu' di 20 minuti tra un risultato e la sua pubblicazione (solo a fine budget)
ROUND_TIPO = 16             # round swiss di un regionale tipo
QUOTA_GRUPPI = 0.6          # gruppo = tavoli del round x 0,6 diviso le pubblicazioni del round: cosi' si usa quasi esattamente il budget
GRUPPO_MIN = 3              # mai una pubblicazione per meno di 3 tavoli nuovi (salvo il tempo massimo)
DISTANZA_MIN = 2 * 60       # almeno 2 minuti tra due pubblicazioni di parziali: Cloudflare gratuito ne fa una alla volta
ATTESA_MIN_GRUPPO = 6 * 60  # tempo massimo di attesa di un risultato: mai sotto 6 minuti...
ATTESA_PER_GRUPPO = 40      # ...e circa 40 minuti di round diviso le pubblicazioni del round


def cf_conta_mese():
    """Pubblicazioni di questo mese (UTC) sul progetto Cloudflare Pages, lette dall'API di Cloudflare. None se non si riesce."""
    acc, tok = os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""), os.environ.get("CLOUDFLARE_API_TOKEN", "")
    proj = os.environ.get("CF_PAGES_PROJECT", "").strip()
    mese = time.strftime("%Y-%m", time.gmtime())
    n = 0
    try:
        for page in range(1, 31):       # 25 per pagina, le piu' recenti prima: ci si ferma al mese precedente
            req = urllib.request.Request("https://api.cloudflare.com/client/v4/accounts/%s/pages/projects/%s/deployments?per_page=25&page=%d"
                                         % (acc, proj, page), headers={"Authorization": "Bearer " + tok, "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r).get("result") or []
            if not res:
                return n
            for d in res:
                c = str(d.get("created_on") or "")[:7]
                if c == mese:
                    n += 1
                elif c and c < mese:
                    return n
        return n
    except (OSError, ValueError) as e:
        print("Conteggio delle pubblicazioni di Cloudflare non letto (%s): i parziali restano ogni 10-12 minuti." % str(e)[:120])
        return None


def cf_usate():
    global cf_usate_mese, cf_mese
    mese = time.strftime("%Y-%m", time.gmtime())
    if cf_mese != mese:
        cf_mese, cf_usate_mese = mese, cf_conta_mese()
        if cf_usate_mese is not None:
            print("Pubblicazioni su Cloudflare questo mese: %d su %d (riserva %d)." % (cf_usate_mese, CF_LIMITE_MESE, CF_RISERVA))
    return cf_usate_mese


def regionali_rimasti(events, t=None):
    """Regionali di questo mese (UTC) non ancora finiti, compreso quello in corso: almeno 1."""
    mese = time.strftime("%Y-%m", time.gmtime(t if t is not None else time.time()))
    n = sum(1 for e in events if e.get("status") != "finished" and ((e.get("start") or "")[:7] == mese or e.get("status") == "running"))
    return max(1, n)


def parziali_regionale(events, usate=None):
    """Quante pubblicazioni di risultati parziali restano per ogni regionale del mese. None = conteggio non disponibile."""
    if usate is None:
        if not cf_enabled():
            return None
        usate = cf_usate()
        if usate is None:
            return None
    restano = CF_LIMITE_MESE - CF_RISERVA - usate
    return max(0.0, restano / regionali_rimasti(events) - FISSE_PER_REGIONALE)


def regola_parziali(events, tavoli, usate=None):
    """(tavoli, secondi): i parziali si pubblicano appena «tavoli» tavoli nuovi hanno il risultato, o comunque dopo «secondi»
    dal primo risultato in attesa. Calcolati sulle pubblicazioni rimaste nel mese, cosi' le 500 bastano per tutti i regionali."""
    vecchio = LIVE_PAUSA_PIENO if mese_pieno else LIVE_PAUSA
    p = parziali_regionale(events, usate)
    if p is None:                                # conteggio non letto: solo a tempo, come prima (10-12 minuti)
        return 10 ** 9, vecchio
    per_round = p / ROUND_TIPO
    if per_round < 1:                            # budget quasi finito: un parziale ogni 20 minuti al massimo
        return 10 ** 9, PARZIALI_MAX
    gruppo = max(GRUPPO_MIN, int(math.ceil(max(1, tavoli) * QUOTA_GRUPPI / per_round)))
    attesa = int(min(PARZIALI_MAX, max(ATTESA_MIN_GRUPPO, ATTESA_PER_GRUPPO * ROUND_TIPO / p * 60)))
    return gruppo, attesa


# ---------- modo live ----------

LIVE_MIN = 3 * 60          # secondi: controlli a intervalli casuali tra 3 e 5 minuti
LIVE_MAX = 5 * 60
LIVE_PAUSA = 10 * 60       # dopo un salvataggio con dati nuovi: nessun controllo per 10 minuti, poi uno subito (misurato al Day 1 di Danzica: ~4 pubblicazioni/ora con 12 minuti)
LIVE_PAUSA_PIENO = 12 * 60  # dal 4° torneo del mese in poi la pausa sale a 12 minuti (per non avvicinarsi al limite di pubblicazioni di Cloudflare)
EVENTI_MESE_PIENO = 4
LIVE_RILANCIO_DA = 292 * 60  # dopo 4 ore e 52 di lavoro: il cambio turno avviene al primo round nuovo (pairings appena usciti); la finestra fino al limite dura 53 minuti, quanto un round
FINALE_ORE = 1             # dopo la finale della Top 8 (risultato scritto) si continua per 1 ora, poi ultimo salvataggio e stop
FINITO_PRESTO_ORE = 3      # Pokedata puo' segnare "finito" un regionale in due fasi mentre il giorno 2 e' ancora da giocare: se lo avevamo visto in corso e i suoi dati sono stati aggiornati da meno di 3 ore, si continua a seguirlo
LIVE_PAUSA_CUT = 5 * 60    # durante la Top 8 (quarti, semifinali, finale): la pausa dopo un salvataggio con dati nuovi e' di 5 minuti
                           # (e' il numero che decide quanto e' "live" il sito: piu' basso = piu' veloce ma piu' pubblicazioni all'ora)
LIVE_MAX_RUN = 345 * 60    # si ferma da solo prima del limite di 355 minuti del flusso
LIVE_PAUSA_PAIRINGS = 18 * 60  # dopo i pairings di un round nuovo: 18 minuti senza controlli (si gioca, i primi tavoli finiscono dopo)
LIVE_RISULTATI = 2 * 60    # dopo la pausa dei pairings, finche' il round e' aperto: un controllo ogni 2 minuti (una richiesta a Pokedata per regionale)
ATTESA_PAIRINGS = 20 * 60  # dopo la chiusura di un round, per 20 minuti si controlla ogni 2 minuti: i pairings del round dopo escono di solito entro 10-15
LISTA_OGNI = 10 * 60       # durante la diretta l'elenco dei regionali si rilegge al massimo ogni 10 minuti (meno richieste a Pokedata)
LIVE_GIT_EVERY = 2 * 60 * 60   # con Cloudflare attivo: su GitHub si salva al massimo ogni 2 ore (e alla fine)
GIT_RETRY_AFTER = 15 * 60       # se il salvataggio su GitHub fallisce: nuovo tentativo dopo 15 minuti (non a ogni controllo)
git_block = 0                   # fino a che ora non riprovare dopo un errore


def mark(x):
    global any_changed
    any_changed = any_changed or bool(x)
    return x


def cf_enabled():
    return bool(os.environ.get("CF_PAGES_PROJECT", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN") and os.environ.get("CLOUDFLARE_ACCOUNT_ID"))


def cf_deploy():
    """Carica la cartella vgcstats/ su Cloudflare Pages con wrangler. True se riuscito; altrimenti si usa GitHub."""
    project = os.environ.get("CF_PAGES_PROJECT", "").strip()
    stage = tempfile.mkdtemp(prefix="vgcs_cf_")
    try:
        if os.path.isdir(OUT):
            shutil.copytree(OUT, stage, dirs_exist_ok=True)
        with open(os.path.join(stage, "_headers"), "w", encoding="utf-8") as f:   # permette all'app di leggere i file da un altro indirizzo
            f.write("/*\n  Access-Control-Allow-Origin: *\n  Cache-Control: public, max-age=0, must-revalidate\n")
        r = subprocess.run(["wrangler", "pages", "deploy", stage, "--project-name", project, "--branch", "main", "--commit-dirty=true"],
                           capture_output=True, text=True, timeout=240)
        if r.returncode == 0:
            global cf_usate_mese
            if cf_usate_mese is not None and cf_mese == time.strftime("%Y-%m", time.gmtime()):
                cf_usate_mese += 1
            print("Dati pubblicati su Cloudflare (%s)%s." % (project, " - pubblicazione %d del mese" % cf_usate_mese if cf_usate_mese is not None else ""))
            return True
        print("Cloudflare non riuscito: %s" % (r.stderr or r.stdout).strip()[-300:])
        return False
    except (OSError, subprocess.SubprocessError) as e:
        print("Cloudflare non riuscito: %s" % str(e)[:200])
        return False
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def cf_test():
    if not cf_enabled():
        print("Cloudflare non e' configurato: servono la variabile CF_PAGES_PROJECT e i segreti CLOUDFLARE_API_TOKEN e CLOUDFLARE_ACCOUNT_ID.")
        return 1
    ok = cf_deploy()
    if ok:
        print("Prova riuscita. Apri https://%s.pages.dev/index.json per vedere i dati." % os.environ.get("CF_PAGES_PROJECT", "").strip())
    return 0 if ok else 1


def publish(changed, commit, final, now=time.time):
    """Pubblica i dati: Cloudflare a ogni salvataggio nuovo (se attivo), GitHub subito o ogni 2 ore se Cloudflare ha funzionato."""
    global last_git, git_block
    cf_ok = bool(changed and cf_enabled() and cf_deploy())
    if not commit:
        return
    if cf_ok and not final and not unpushed and last_git is not None and now() - last_git < LIVE_GIT_EVERY:
        print("Dati gia' online su Cloudflare: il salvataggio su GitHub puo' attendere.")
        return
    if unpushed and not final and now() < git_block:
        print("Salvataggio su GitHub in pausa dopo l'errore: riprovo piu' tardi (i dati sono comunque online).")
        return
    ok = git_publish()
    last_git = now()
    git_block = now() + GIT_RETRY_AFTER if ok is False else 0


def _gitout(r):
    return ((r.stderr or "") + " " + (r.stdout or "")).strip().replace("\n", " | ")[:260]


def git_reapply(run, message):
    """Ultima risorsa: si scarica la versione attuale del repo e si rimettono sopra i file dei dati
    (il bot e' l'unico che li scrive; gli altri file del repo restano come li hai caricati tu). Ritorna True o il motivo dell'errore."""
    tmp = tempfile.mkdtemp()
    try:
        b = run("git", "symbolic-ref", "--short", "HEAD")
        br = b.stdout.strip()
        if b.returncode != 0 or not br:
            return "ramo non trovato"
        shutil.copytree(OUT, os.path.join(tmp, "d"))
        f = run("git", "fetch", "origin", br)
        if f.returncode != 0:
            return "fetch: " + _gitout(f)
        run("git", "rebase", "--abort")
        r = run("git", "reset", "--hard", "FETCH_HEAD")
        if r.returncode != 0:
            return "reset: " + _gitout(r)
        shutil.copytree(os.path.join(tmp, "d"), OUT, dirs_exist_ok=True)
        run("git", "add", "-A", OUT)
        if run("git", "diff", "--staged", "--quiet").returncode != 0:
            c = run("git", "commit", "-m", message)
            if c.returncode != 0:
                return "commit: " + _gitout(c)
        q = run("git", "push")
        return True if q.returncode == 0 else "push: " + _gitout(q)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def git_publish(message="VGC Stats: aggiornamento dati (live)"):
    """Salva e pubblica la cartella vgcstats/ con git. Se il repo e' cambiato nel frattempo (per esempio hai caricato dei file),
    si riallinea da solo; se non riesce, stampa il motivo e riprova piu' tardi."""
    global unpushed

    def run(*cmd):
        return subprocess.run(cmd, capture_output=True, text=True)
    run("git", "config", "user.name", "bot")
    run("git", "config", "user.email", "bot@users.noreply.github.com")
    run("git", "add", "-A", OUT)
    if run("git", "diff", "--staged", "--quiet").returncode != 0:
        c = run("git", "commit", "-m", message)
        if c.returncode != 0:
            print("Salvataggio git non riuscito: %s" % _gitout(c)[:200])
            return False
        unpushed = True
    if not unpushed:
        return True
    last = ""
    for _ in range(3):
        p = run("git", "pull", "--rebase", "--autostash", "-X", "theirs")
        if p.returncode == 0:
            q = run("git", "push")
            if q.returncode == 0:
                unpushed = False
                print("Dati pubblicati.")
                return True
            last = "push: " + _gitout(q)
        else:
            last = "pull: " + _gitout(p)
            run("git", "rebase", "--abort")
        r = git_reapply(run, message)
        if r is True:
            unpushed = False
            print("Dati pubblicati (dopo aver riallineato il repo).")
            return True
        last += " || riallineamento: " + str(r)
        time.sleep(5)
    print("Pubblicazione non riuscita (%s)." % last[:420])
    return False


def recent_unfinished(events, days=3, limit=2):
    """Regionali finiti da poco e non ancora raccolti per intero: servono per l'ultimo salvataggio."""
    lim = time.strftime("%Y-%m-%d", time.gmtime(time.time() - days * 86400))
    out = [e for e in events if e["status"] == "finished" and e["players"] and (e["end"] or e["start"] or "9999-12-31") >= lim
           and not load(os.path.join(OUT, e["id"], "meta.json"), {}).get("complete")]
    return out[:limit]


def parse_utc(txt):
    """'2026-11-01 08:36:44' (ora UTC, come la scrive Pokedata) -> secondi, oppure None."""
    try:
        return calendar.timegm(time.strptime(txt[:19], "%Y-%m-%d %H:%M:%S"))
    except (ValueError, TypeError):
        return None


def fine_con_margine(e):
    """Ultimo giorno (UTC) in cui un torneo puo' essere ancora in corso: data di fine + 1 giorno, perche' i tornei
    in America finiscono la sera, quando in UTC e' gia' il giorno dopo (es. LAIC a San Paolo, UTC-3)."""
    fine = (e.get("end") or "")[:10]
    try:
        return time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(fine, "%Y-%m-%d")) + 86400))
    except ValueError:
        return fine


def ancora_vivo(e, t=None):
    """Pokedata dice 'finito', ma lo avevamo visto in corso, non e' stato completato e i dati si muovono ancora: di solito e' la
    pausa tra i due giorni o la fase 2. Conta l'ultimo cambiamento dei NOSTRI dati (meta.updated) oppure l'orario di Pokedata
    (che pero' viene scritto una volta sola, quando segna 'finito', quindi da solo non basta). Si continua a seguirlo."""
    if e.get("status") != "finished":
        return False
    meta = load(os.path.join(OUT, e["id"], "meta.json"), {})
    t = time.time() if t is None else t
    if meta.get("finale_alle") and t - meta["finale_alle"] < FINALE_ORE * 3600:
        return True                              # finale vista da meno di 1 ora: si segue fino all'ultimo salvataggio
    if not meta.get("finale_alle"):              # finale della Top 8 non ancora vista
        oggi = time.strftime("%Y-%m-%d", time.gmtime(t))
        if (e.get("start") or "9999")[:10] <= oggi <= fine_con_margine(e):
            return True                          # siamo nei giorni del torneo: Pokedata segna «finito» a fine giornata (Internazionali: 3 giorni)
        recente = parse_utc(e.get("updated") or "")
        if (e.get("rounds") or 0) > (meta.get("rounds") or 0) and recente is not None and t - recente < FINITO_PRESTO_ORE * 3600:
            return True                          # Pokedata ha piu' round di quelli salvati e si e' mosso da poco: il torneo continua
    if meta.get("status") != "running" or meta.get("complete"):
        return False
    for txt in (e.get("updated") or "", (meta.get("updated") or "")[:16] + ":00" if meta.get("updated") else ""):
        ts = parse_utc(txt)
        if ts is not None and -600 <= t - ts < FINITO_PRESTO_ORE * 3600:
            return True
    return False


def eventi_forzati(t=None):
    """Id dei regionali da considerare 'in corso' a mano: file forza_live.txt nella radice del repo, una riga per torneo:
    id [ultimo giorno AAAA-MM-GG in UTC]   (le righe con # o gia' scadute sono ignorate)."""
    oggi = time.strftime("%Y-%m-%d", time.gmtime(t if t is not None else time.time()))
    out = set()
    try:
        with open(os.environ.get("VGC_FORZA_FILE") or "forza_live.txt") as f:
            for riga in f:
                parti = riga.split("#")[0].split()
                if parti and not (len(parti) > 1 and parti[1] < oggi):
                    out.add(parti[0])
    except OSError:
        pass
    return out


def eventi_del_mese(events, t=None):
    """Quanti tornei sono iniziati nel mese in corso (UTC), compreso quello in corso (che puo' non avere ancora la data)."""
    g = time.gmtime(t if t is not None else time.time())
    mese, oggi = "%04d-%02d" % (g.tm_year, g.tm_mon), time.strftime("%Y-%m-%d", g)
    n = 0
    for e in events:
        st = (e.get("start") or "")[:10]
        if st and st[:7] == mese and st <= oggi:
            n += 1
        elif not st and e.get("status") == "running":
            n += 1
    return n


def live_cycle(write):
    """Un controllo. Ritorna (dati_cambiati, ancora_in_corso)."""
    global used, cut_active, mese_pieno, turno_nuovo, round_aperto, lista_cache, lista_alle
    turno_nuovo = False
    eventi_round.clear()
    round_aperto = False
    used = 0                                   # il limite di richieste vale per ogni controllo
    if lista_cache is None or time.time() - lista_alle >= LISTA_OGNI:
        lista_cache, lista_alle = list_events(), time.time()
    events = json.loads(json.dumps(lista_cache))   # copia: i cambi di stato di questo giro non toccano l'elenco salvato
    pieno = eventi_del_mese(events) >= EVENTI_MESE_PIENO
    if pieno != mese_pieno:
        mese_pieno = pieno
        if pieno:
            print("Tornei di questo mese: %d. La pausa sale a %d minuti per non avvicinarsi al limite di Cloudflare." % (eventi_del_mese(events), LIVE_PAUSA_PIENO // 60))
    forzati = eventi_forzati()
    for e in events:
        meta_e = load(os.path.join(OUT, e["id"], "meta.json"), {})
        fa = meta_e.get("finale_alle")
        if fa and time.time() - fa >= FINALE_ORE * 3600:
            e["status"] = "finished"
            e["fine_forzata"] = True
            if not meta_e.get("complete") and e["id"] not in fine_avvisati:
                fine_avvisati.add(e["id"])
                print("La finale della Top 8 di %s e' finita da piu' di %d ora: ultimo salvataggio e poi mi fermo." % (e["name"], FINALE_ORE))
        elif e["id"] in forzati:
            e["status"] = "running"
            e["forzato"] = True
            if e["id"] not in avvisati:
                avvisati.add(e["id"])
                print("%s tenuto in corso a mano (file forza_live.txt): lo seguo fino alla finale della Top 8 o alla data scritta nel file." % e["name"])
        elif ancora_vivo(e):
            e["status"] = "running"
            e["forzato"] = True
            if e["id"] not in avvisati:
                avvisati.add(e["id"])
                print("Pokedata segna «finito» %s, ma i dati sono stati aggiornati da meno di %d ore: continuo a seguirlo." % (e["name"], FINITO_PRESTO_ORE))
    running = [e for e in events if e["status"] == "running"]
    todo = running + [e for e in recent_unfinished(events) if e not in running]
    if not todo:
        return False, False   # il messaggio lo scrive il ciclo che chiama (una riga sola)
    changed = False
    ended = False
    try:
        for e in todo:
            if collect(e, write):
                changed = True
            st = last_status.get(e["id"])
            if st and st != e["status"]:
                ended = ended or st == "finished"
                e["status"] = st
        if ended:                              # appena finito: elenco aggiornato (vincitori) per l'ultimo salvataggio
            lista_cache, lista_alle = list_events(), time.time()
            events = json.loads(json.dumps(lista_cache))
    except Budget:
        print("Raggiunto il massimo di richieste di questo controllo: il resto al prossimo.")
    if write and save_index(events):
        changed = True
    cut_active = any(e["status"] == "running" and cut_state.get(e["id"]) for e in events)
    return changed, any(e["status"] == "running" for e in events)


CODICE_OGNI = 10 * 60   # ogni 10 minuti controlla se su GitHub e' stata caricata una versione nuova di questo file


def codice_cambiato(mio=[None]):
    """True se su GitHub c'e' un vgc_stats.py diverso da quello che sta girando (lo hai appena caricato):
    il giro in corso cambia turno e quello nuovo parte con il codice nuovo, senza aspettare la fine del giro (fino a 6 ore)."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return False
    try:
        if mio[0] is None:
            with open(os.path.abspath(__file__), "rb") as f:
                mio[0] = hashlib.sha256(f.read()).hexdigest()
        import urllib.request
        url = "https://raw.githubusercontent.com/%s/main/vgc_stats.py?t=%d" % (repo, int(time.time()))
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as r:
            online = r.read()
        return len(online) > 1000 and hashlib.sha256(online).hexdigest() != mio[0]
    except Exception:
        return False


def segnala_rilancio():
    """Il tempo del lavoro sta per finire ma il torneo continua: lascia un segno e il flusso lancia subito il turno dopo,
    senza aspettare il programma di GitHub (che puo' ritardare anche di mezz'ora o saltare un giro)."""
    nome = os.environ.get("VGC_RILANCIA_FILE") or (".vgc_rilancia" if os.environ.get("GITHUB_ACTIONS") == "true" else "")
    if nome:
        try:
            with open(nome, "w") as f:
                f.write("1")
        except OSError:
            pass


def live(write, commit, max_cycles=0, max_run=LIVE_MAX_RUN, now=time.time, sleep=time.sleep, rnd=random.uniform):
    """Controlli ripetuti finche' un regionale e' in corso. Pubblica «a eventi»: pairings, round chiuso e risultati della Top 8 subito;
    i risultati parziali a gruppi: appena un certo numero di tavoli ha il risultato, o dopo un tempo massimo (regola_parziali)."""
    global LIVE_ATTIVO, tavoli_nuovi, tavoli_round
    LIVE_ATTIVO = bool(write)
    t0 = now()
    n = 0
    guasti = 0                                 # controlli di fila falliti per un problema di rete
    ultima_pub = 0.0                           # momento dell'ultima pubblicazione (Cloudflare o GitHub)
    in_sospeso = False                         # dati nuovi gia' salvati ma non ancora pubblicati (parziali in attesa del loro turno)
    pairings_entro = 0.0                       # fino a quando si aspettano i pairings del round dopo (controlli ogni 2 minuti)
    sospeso_da = 0.0                           # quando e' arrivato il primo risultato non ancora pubblicato
    codice_visto = now()                       # ultimo controllo della versione del codice su GitHub

    def pubblica_ora(final):
        nonlocal ultima_pub, in_sospeso
        global tavoli_nuovi
        publish(True, commit, final, now)
        ultima_pub, in_sospeso, tavoli_nuovi = now(), False, 0

    while True:
        n += 1
        stop = None
        tavoli_round = 0
        try:
            changed, going = live_cycle(write)
            guasti = 0
        except Stop as e:
            stop, changed, going = e, False, False
        except (OSError, ValueError) as e:       # rete, tempo scaduto, risposta illeggibile: si riprova al giro dopo
            guasti += 1
            print("Controllo %d non riuscito (%s). Tentativo %d di 4." % (n, str(e)[:120], guasti))
            if guasti >= 4:
                if write and in_sospeso:
                    pubblica_ora(True)
                print("Troppi errori di fila: mi fermo, riparte il prossimo giro programmato.")
                return 1
            if max_cycles and n >= max_cycles:
                return 1
            wait = rnd(LIVE_MIN, LIVE_MAX)
            if now() - t0 + wait > max_run:
                if write and in_sospeso:
                    pubblica_ora(True)
                print("Limite di tempo quasi raggiunto: mi fermo e lancio subito il turno successivo.")
                segnala_rilancio()
                return 0
            sleep(wait)
            continue
        final = bool(stop) or not going or bool(max_cycles and n >= max_cycles)
        if write and changed and not in_sospeso:
            in_sospeso, sospeso_da = True, now()
        # «subito» solo con Cloudflare: senza, si pubblica su GitHub Pages (circa 10 pubblicazioni all'ora) e restano le pause di prima
        subito = bool(eventi_round & {"pairings", "chiuso", "top8"}) and cf_enabled()
        gruppo, attesa_max = regola_parziali(lista_cache or [], tavoli_round)
        gruppo_pronto = now() - ultima_pub >= DISTANZA_MIN and (tavoli_nuovi >= gruppo or now() - sospeso_da >= attesa_max)
        if write and in_sospeso and (subito or final or not cf_enabled() or gruppo_pronto):
            perche = ", ".join(sorted(eventi_round)) if subito else ("ultimo salvataggio" if final else "risultati parziali")
            print("Pubblico adesso (%s)." % perche)
            pubblica_ora(final)
        elif write and (unpushed or stop):       # niente di nuovo da mostrare: solo il salvataggio di riserva su GitHub, se rimasto indietro
            publish(False, commit, final, now)
        if stop:
            print("STOP: %s - mi fermo qui" % stop)
            return 1
        if not going:
            print("Nessun regionale in corso e niente da completare: mi fermo.")
            return 0
        if max_cycles and n >= max_cycles:
            return 0
        if write and turno_nuovo and now() - t0 >= LIVE_RILANCIO_DA:
            print("Round nuovo appena iniziato dopo %d minuti di lavoro: cambio turno adesso, i primi risultati arrivano tra almeno 18 minuti." % ((now() - t0) // 60))
            if in_sospeso:
                pubblica_ora(False)
            if commit and cf_enabled():
                git_publish()
            segnala_rilancio()
            return 0
        if write and now() - codice_visto >= CODICE_OGNI:
            codice_visto = now()
            if codice_cambiato():
                print("Su GitHub c'e' una versione nuova di vgc_stats.py: cambio turno adesso, il prossimo giro parte con il codice nuovo.")
                if in_sospeso:
                    pubblica_ora(False)
                if commit and cf_enabled():
                    git_publish()
                segnala_rilancio()
                return 0
        # quanto aspettare prima del prossimo controllo
        if "chiuso" in eventi_round:
            pairings_entro = now() + ATTESA_PAIRINGS
        if "pairings" in eventi_round:
            pairings_entro = 0.0
        if not cf_enabled():                     # senza Cloudflare (solo GitHub Pages, ~10 pubblicazioni all'ora): tempi di prima
            pausa = LIVE_PAUSA_PIENO if mese_pieno else LIVE_PAUSA
            wait = (LIVE_PAUSA_CUT if cut_active else pausa) if (write and changed) else rnd(LIVE_MIN, LIVE_MAX)
            perche = "senza Cloudflare: tempi di prima"
        elif "pairings" in eventi_round and not cut_active:
            wait, perche = LIVE_PAUSA_PAIRINGS, "pairings appena usciti: si gioca"
        elif round_aperto or in_sospeso:
            wait, perche = LIVE_RISULTATI, "round in corso"
        elif now() < pairings_entro:
            wait, perche = LIVE_RISULTATI, "round chiuso: aspetto i pairings del prossimo"
        else:
            wait, perche = rnd(LIVE_MIN, LIVE_MAX), "in attesa del prossimo round"
        if now() - t0 + wait > max_run:
            print("Limite di tempo quasi raggiunto: mi fermo e lancio subito il turno successivo.")
            if write and in_sospeso:
                pubblica_ora(False)
            if write and commit and cf_enabled():
                git_publish()
            segnala_rilancio()
            return 0
        print("Controllo %d fatto%s. Prossimo tra %.0f minuti (%s%s)." % (
            n, (" (dati nuovi salvati)" if (write and changed) else "") + (" - Top 8 in corso" if cut_active else ""), wait / 60.0, perche,
            ("; parziali ogni %d tavoli o %.0f min, %d in attesa" % (gruppo, attesa_max / 60.0, tavoli_nuovi)) if (write and cf_enabled()) else ""))
        sleep(wait)


def main():
    global budget
    reg_remoti()   # regolamenti nuovi visti da Victory Road (M-D, M-E...): il cambio di regolamento avviene da solo
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true", help="elenco di tutti i regionali")
    g.add_argument("--id", help="id Pokedata del regionale, es. 1000076")
    g.add_argument("--auto", action="store_true", help="regionali in corso + finiti non ancora raccolti")
    g.add_argument("--live", action="store_true", help="controlli ripetuti finche' un regionale e' in corso")
    g.add_argument("--cf-test", action="store_true", help="prova di Cloudflare: carica i dati gia' presenti")
    ap.add_argument("--write", action="store_true", help="salva i file in vgcstats/ (senza: prova senza salvare nulla)")
    ap.add_argument("--commit", action="store_true", help="con --live --write: pubblica i dati con git dopo ogni salvataggio")
    ap.add_argument("--max-cycles", type=int, default=0, help="con --live: massimo numero di controlli (0 = senza limite)")
    ap.add_argument("--max-events", type=int, default=2, help="con --auto: quanti regionali finiti non raccolti per giro")
    a = ap.parse_args()
    budget = int(os.environ.get("VGC_BUDGET", "6"))
    print("Versione del collettore: 2026-12-01a (torneo completo e finale della Top 8 finita da 1 ora = finito subito nell'elenco, anche se Pokedata lo lascia «in corso»; sconfitte a tavolino di RK9 riconosciute e mostrate come tali, non come bye; parte anche solo con RK9 se Pokedata non ha ancora i dati; RK9 fonte principale di abbinamenti, risultati e classifica con Pokedata di riserva automatica, interruttore RK9_ATTIVO; regola fissa: mai chiuso prima della finale della Top 8; se carichi una versione nuova il giro in corso cambia turno entro 10 minuti; non chiude il torneo se l'elenco di Pokedata lo da' ancora in corso, tutte le forme dei Pokemon prese da Showdown, pubblicazione a eventi: pairings, round chiuso e Top 8 subito, 18 minuti di pausa dopo i pairings, parziali a gruppi di tavoli secondo le pubblicazioni di Cloudflare rimaste nel mese, segue i tornei di piu' giorni anche se Pokedata li segna «finito» a fine giornata, elenco dei regionali riletto ogni 10 minuti; segue da solo i tornei che Pokedata lascia «non iniziato» anche se sono partiti, mette da solo la data di partenza se Pokedata non la da' (file date_manuali.json per le eccezioni), rilancio automatico: cambio turno al primo round nuovo dopo 4 ore e 52, segue il regionale anche se Pokedata lo segna «finito» troppo presto o se scrivi il suo id in forza_live.txt, si ferma 1 ora dopo la finale della Top 8, salvataggio su GitHub robusto, pausa 10 minuti (12 dal 4° torneo del mese), Top 8 ogni 5 minuti)")
    print("%s - massimo %d richieste" % ("SALVATAGGIO" if a.write else "PROVA (non salva nulla)", budget))
    try:
        if a.cf_test:
            return cf_test()
        if a.live:
            return live(a.write, a.commit, a.max_cycles)
        if a.list or a.auto:
            events = list_events()
            print("Regionali trovati: %d - regolamento attuale: %s" % (len(events), current_reg(events)))
            for e in events[:8]:
                m = (e.get("winners") or {}).get("masters")
                print("  %s  %-22s %-9s %5d giocatori  %-5s vincitore: %s%s" % (e["start"], e["city"][:22], e["status"], e["players"], e["reg"],
                      m["name"] if m else "-", " [ITALIA]" if m and m["cc"] == "IT" else ""))
            if a.list:
                if a.write:
                    print("Elenco salvato." if mark(save_index(events)) else "Elenco invariato.")
                return 0
            todo = [e for e in events if e["status"] == "running"]
            todo += [e for e in events if e["status"] == "finished" and e["players"]
                     and not load(os.path.join(OUT, e["id"], "meta.json"), {}).get("complete")][:a.max_events]
            print("Da raccogliere ora: %s" % (", ".join(e["city"] for e in todo) or "niente"))
            for e in todo:
                mark(collect(e, a.write))
            if a.write:
                mark(save_index(events))
            return 0
        events = list_events()
        ev = next((e for e in events if e["id"] == a.id), None)
        if not ev:
            print("Regionale %s non trovato nell'elenco di Pokedata." % a.id)
            return 1
        mark(collect(ev, a.write))
        if a.write:
            mark(save_index(events))
        if not a.write:
            print("\nPROVA finita: non e' stato salvato nulla.")
        return 0
    except Budget:
        print("Raggiunto il massimo di richieste: rilancia.")
        return 0
    except Stop as e:
        print("STOP: %s - mi fermo qui" % e)
        return 1
    finally:
        if a.write and any_changed and cf_enabled():     # giro normale che ha salvato: Cloudflare non deve restare indietro
            cf_deploy()


if __name__ == "__main__":
    sys.exit(main())
