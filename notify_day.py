#!/usr/bin/env python3
"""Avviso «Iniziato il Day 1 / Day 2» di Regionali e VR (dal 12 dicembre 2026).

Lo lanciano DA SOLE le dirette: quella dei Regionali (vgc_stats.py di questo repo) e quella dei VR (repo VGCdatiAK, con la chiave
AVVISI_TOKEN), appena escono gli abbinamenti del round 1 (Day 1) o del primo round della fase 2 (Day 2). Non serve lanciarlo a mano.
Canali gia' esistenti, nessuna casella nuova: Regionali -> «regionali», VR -> «vr» (Victory Road).
Lo stato (notify_day_state.json) evita di mandare due volte lo stesso avviso anche se la diretta si riavvia."""
import json, os, re, sys
from datetime import datetime, timedelta, timezone

import update_events as ue
from notify_live import slug_nome

STATE = "notify_day_state.json"
MAX_GIORNI = 4      # niente avvisi per tornei iniziati da piu' di 4 giorni
TENUTI = 120


def testo(tipo, nome, giorno):
    titolo = nome + ": iniziato il Day %d" % giorno
    if giorno == 1:
        corpo = "Sono usciti gli abbinamenti del primo round. Classifica e abbinamenti in diretta su rAKings."
    else:
        corpo = "Sono usciti gli abbinamenti del primo round del Day 2. Guarda chi è passato e segui la classifica in diretta su rAKings."
    return titolo, corpo


def main(env=None, ora=None):
    e = env if env is not None else os.environ
    if not (e.get("NTFY_PREFIX") or ue.push_on()):
        print("Avviso inizio Day: notifiche non configurate, niente da fare.")
        return 0
    tipo, eid = (e.get("AV_TIPO") or "").strip().lower(), (e.get("AV_ID") or "").strip()
    nome, giorno, data = (e.get("AV_NOME") or "").strip(), (e.get("AV_GIORNO") or "").strip(), (e.get("AV_DATA") or "").strip()
    ok_id = re.fullmatch(r"\d{1,10}", eid) if tipo == "reg" else re.fullmatch(r"vr-[a-z0-9-]{2,40}", eid) if tipo == "vr" else None
    if not ok_id or giorno not in ("1", "2") or not nome or len(nome) > 80:
        print("Avviso inizio Day: dati non validi (tipo=%r, id=%r, giorno=%r, nome=%r): non mando niente." % (tipo, eid, giorno, nome))
        return 0
    adesso = ora or datetime.now(timezone.utc)
    try:
        d = datetime.strptime(data[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        if adesso - d > timedelta(days=MAX_GIORNI):
            print("Avviso inizio Day: il torneo e' del %s, da piu' di %d giorni: non mando niente." % (data[:10], MAX_GIORNI))
            return 0
    except ValueError:
        pass
    chiave = "%s|%s|%s" % (tipo, eid, giorno)
    st = ue.load(STATE, None)
    st = st if isinstance(st, dict) else {}
    sent = [x for x in (st.get("sent") or []) if isinstance(x, dict)]
    if any(x.get("k") == chiave for x in sent):
        print("Avviso inizio Day: %s gia' mandato, non lo rimando." % chiave)
        return 0
    g = int(giorno)
    titolo, corpo = testo(tipo, nome, g)
    base = ue.sito_url("").split("#")[0]
    if tipo == "reg":
        canale, click = "regionali", base + "#stats-reg-" + eid
    else:
        sl = slug_nome(nome)
        canale, click = "vr", base + "#stats-vr" + ("-" + sl if sl else "")
    print("Avviso inizio Day (%s): %s | %s" % (canale, titolo, corpo))
    try:
        ue.deliver(canale, titolo, corpo, click)
    except Exception as ex:
        print("Avviso inizio Day NON inviato: %s" % str(ex)[:160])
        return 1
    sent.append({"k": chiave, "nome": nome, "t": adesso.strftime("%Y-%m-%dT%H:%M:%SZ")})
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump({"sent": sent[-TENUTI:]}, f, ensure_ascii=False, indent=1)
    print("Avviso inizio Day inviato e stato aggiornato.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
