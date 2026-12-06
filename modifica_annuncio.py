#!/usr/bin/env python3
"""Modifica un annuncio della bacheca (annunci.json): CANCELLA, FISSA in alto o TOGLI dall'alto.
Lo lancia SOLO il Worker (flusso «Rimuovi annuncio partner»):
  - dalla pagina admin di Andrea (AR_CHI=admin): qualsiasi annuncio, tutte e tre le azioni;
  - dalla pagina di Francesco (AR_CHI=pardini): solo i SUOI annunci, solo fissa / togli dall'alto.
Annunci fissati: al massimo FISSI_MAX per persona (Andrea = annunci senza partner o «rakings»; Francesco = «pardini").
Se se ne fissa uno in piu', il piu' vecchio fissato della stessa persona torna normale da solo."""
import os, re, sys, time

import locali_comune as LC

FISSI_MAX = 3
AZIONI = ("cancella", "fissa", "sblocca")


def di_chi(v):
    return "francesco" if v.get("partner") == "pardini" else "andrea"


def main(env=None, radice=".", ora=None):
    e = env if env is not None else os.environ
    id_ = (e.get("AR_ID") or "").strip()
    az = (e.get("AR_AZIONE") or "cancella").strip()
    chi = (e.get("AR_CHI") or "admin").strip()
    if not re.fullmatch(r"\d{1,11}", id_) or az not in AZIONI or chi not in ("admin", "pardini"):
        print("Richiesta non valida: non tocco niente.")
        return 1
    if chi == "pardini" and az == "cancella":
        print("Francesco non puo' cancellare dalla sua pagina: non tocco niente.")
        return 1
    path = os.path.join(radice, LC.ANNUNCI)
    a = LC.carica_annunci(path)
    trovati = [v for v in a["annunci"] if str(v.get("id")) == id_]
    if not trovati:
        print("Nessun annuncio con id %s (gia' tolto): niente da fare." % id_)
        return 0
    v = trovati[0]
    if chi == "pardini" and di_chi(v) != "francesco":
        print("L'annuncio %s non e' di Francesco: non lo tocco." % id_)
        return 0
    if az == "cancella":
        if re.fullmatch(r"img/annunci/\d+\.jpg", v.get("img") or ""):
            try:
                os.remove(os.path.join(radice, v["img"]))
                print("Immagine tolta: %s" % v["img"])
            except OSError:
                pass
        a["annunci"] = [x for x in a["annunci"] if str(x.get("id")) != id_]
        print("Annuncio %s tolto dalla bacheca: «%s»." % (id_, v.get("t", "")))
    elif az == "fissa":
        if v.get("pin"):
            print("L'annuncio %s e' gia' fissato in alto." % id_)
            return 0
        v["pin"] = True
        v["pinT"] = int(ora if ora is not None else time.time())
        stessi = [x for x in a["annunci"] if x.get("pin") and di_chi(x) == di_chi(v)]
        stessi.sort(key=lambda x: (x.get("pinT") or 0, x.get("pub", "")))
        for x in stessi[:max(0, len(stessi) - FISSI_MAX)]:
            x.pop("pin", None)
            x.pop("pinT", None)
            print("Oltre %d fissati: torna normale «%s»." % (FISSI_MAX, x.get("t", "")))
        print("Annuncio %s fissato in alto: «%s»." % (id_, v.get("t", "")))
    else:
        if not v.get("pin"):
            print("L'annuncio %s non era fissato." % id_)
            return 0
        v.pop("pin", None)
        v.pop("pinT", None)
        print("Annuncio %s tolto dall'alto: «%s»." % (id_, v.get("t", "")))
    LC.salva_annunci(a, path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
