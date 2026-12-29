"""Seçilen dönemler için salt okunur, bellekte çalışan LOT denetimi."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import re
import threading

from documents import _prefix


def amount(v):
    return round(float(v or 0), 6)


def generic(code):
    text = (code or "").strip().upper().replace("İ", "I")
    return bool(re.match(r"^(DEVI[RST]|SAYIM|IADE($| )|KARIŞIK ÜRÜN|MUHTELIF|LOT YOK|0+$|[-.]+$)", text))


def opening(fetch, scope):
    f,p = _prefix(*scope)
    return fetch(f"""SELECT a.LOGICALREF fid,a.FICHENO doc,CONVERT(varchar(10),a.DATE_,23) dt,
        l.STOCKREF item,l.LOGICALREF lid,l.SOURCEINDEX wh,
        l.AMOUNT*COALESCE(NULLIF(l.UINFO2,0),1)*1.0/COALESCE(NULLIF(l.UINFO1,0),1) qty,
        t.LOGICALREF sid,t.MAINAMOUNT dist,n.CODE lot,t.INVENNO sw,t.FICHETYPE typ,
        t.ITEMREF si,t.STFICHEREF sh,t.IOCODE io
        FROM {p}_STFICHE a WITH (READCOMMITTED)
        JOIN {p}_STLINE l WITH (READCOMMITTED) ON l.STFICHEREF=a.LOGICALREF
        LEFT JOIN {p}_SLTRANS t WITH (READCOMMITTED) ON t.STTRANSREF=l.LOGICALREF AND t.CANCELLED=0 AND t.LPRODSTAT=0
        LEFT JOIN {p}_SERILOTN n ON n.LOGICALREF=t.SLREF AND n.ITEMREF=t.ITEMREF
        WHERE a.TRCODE=14 AND a.PRODSTAT=0 AND a.CANCELLED=0 AND l.CANCELLED=0 AND l.LPRODSTAT=0
          AND l.STATUS=0 AND l.IOCODE IN (1,2) AND l.LINETYPE NOT IN (2,3,4,7,11)
        ORDER BY l.STOCKREF,l.LOGICALREF,t.LOGICALREF OPTION(MAXDOP 2)""", ())


def catalog(fetch, scope):
    f,_ = _prefix(*scope)
    rows = fetch(f"""SELECT m.LOGICALREF item,m.CODE code,m.NAME title,m.TRACKTYPE track,
        u.CODE unit,m.GUID guid FROM {f}_ITEMS m WITH (READCOMMITTED)
        LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=m.UNITSETREF AND u.MAINUNIT=1
        ORDER BY m.LOGICALREF OPTION(MAXDOP 2)""", ())
    result = {r["item"]: r for r in rows}
    if len(result) != len(rows) or not result:
        raise ValueError("Malzeme kartları veya ana birimler eksik ya da tekrarlı.")
    return result


def closing(fetch, scope):
    _,p = _prefix(*scope)
    stocks = fetch(f"""SELECT STOCKREF item,INVENNO wh,SUM(ONHAND) qty
        FROM LV_{p[3:]}_GNTOTST WHERE INVENNO>=0
        GROUP BY STOCKREF,INVENNO ORDER BY STOCKREF,INVENNO OPTION(MAXDOP 2)""", ())
    lots = fetch(f"""SELECT t.ITEMREF item,t.INVENNO wh,n.CODE lot,t.SLREF sl,
        SUM(CASE WHEN t.IOCODE IN (1,2) THEN t.MAINAMOUNT ELSE -t.MAINAMOUNT END) qty
        FROM {p}_SLTRANS t WITH (READCOMMITTED)
        LEFT JOIN {p}_SERILOTN n ON n.LOGICALREF=t.SLREF AND n.ITEMREF=t.ITEMREF
        WHERE t.LPRODSTAT=0 AND t.CANCELLED=0 AND t.IOCODE IN (1,2,3,4) AND t.INVENNO>=0
        GROUP BY t.ITEMREF,t.INVENNO,n.CODE,t.SLREF
        HAVING ABS(SUM(CASE WHEN t.IOCODE IN (1,2) THEN t.MAINAMOUNT ELSE -t.MAINAMOUNT END))>=0.0000005
        ORDER BY t.ITEMREF,t.INVENNO,t.SLREF OPTION(MAXDOP 2)""", ())
    return stocks, lots


def grouped(rows, field):
    result = defaultdict(list)
    for r in rows:
        result[r[field]].append(r)
    return result


def match(old, new):
    """Bir kart bir kez eşlenir. Önce tekil GUID, sonra kullanılmamış tekil kart kodu."""
    links, used = {}, set()
    for field in ("guid", "code"):
        a, b = grouped(old.values(), field), grouped(new.values(), field)
        for value, before in a.items():
            if not value or (field == "guid" and re.fullmatch(r"[{}0-]+",str(value))):
                continue
            if len(before) != 1 or len(b.get(value, ())) != 1:
                continue
            i, j = before[0]["item"], b[value][0]["item"]
            if j not in links and i not in used:
                links[j] = (i, field)
                used.add(i)
    return links


def compare(old, new, stocks, lots, lines):
    links = match(old, new)
    reverse = {i:j for j,(i,_) in links.items()}
    by_stock, by_lot, by_new = [grouped(rows, "item") for rows in (stocks, lots, lines)]
    results = defaultdict(list)
    ids = set(by_new) | {reverse.get(i,-i) for i in by_lot if i > 0}
    for j in sorted(ids):
        i, method = links.get(j, (-j if j < 0 else None, ""))
        before, after = old.get(i,{}), new.get(j,{})
        outgoing, incoming = by_lot.get(i,[]), by_new.get(j,[])
        if not (before.get("track")==1 or after.get("track")==1 or outgoing or any(t["sid"] for t in incoming)):
            continue
        base, target = Counter(), Counter()
        for r in outgoing:
            base[r["lot"]] += r["qty"]
        total, bad, entries = 0.0, 0, []
        for group in grouped(incoming,"lid").values():
            row = group[0]
            total += row["qty"]
            allocated, invalid = 0.0, False
            for t in group:
                if t["sid"]:
                    valid = (t["si"]==j and t["sh"] in (None,0,t["fid"]) and t["sw"]==t["wh"]
                             and t["io"] in (1,2) and bool((t["lot"] or "").strip()))
                    invalid |= not valid
                    if valid:
                        target[t["lot"]] += t["dist"]
                        allocated += t["dist"]
            failed = invalid or ((after.get("track")==1 or row["sid"]) and amount(row["qty"]-allocated)!=0)
            bad += int(bool(failed))
            for pos,t in enumerate(group):
                entries.append([t["doc"],t["dt"],t["wh"],t["lid"],amount(t["qty"]) if not pos else None,
                                t["lot"],amount(t["dist"]) if t["sid"] else None,t["sid"],t["typ"],"Kontrol" if failed else ""])
        initial = amount(sum(r["qty"] for r in by_stock.get(i,()))) if before else None
        total = amount(total) if after or incoming else None
        comparable = before and after and before["unit"] and before["unit"] == after["unit"]
        diff = amount(total-initial) if comparable else None
        originals = {l for l,q in base.items() if (l or "").strip() and not generic(l) and amount(q)>0}
        missing = {l for l in originals if amount(target[l])<=0}
        changes = {l for l in originals-missing if comparable and amount(target[l]-base[l])}
        shared = any(generic(l) for l in target)
        kinds = []
        if not incoming and originals:
            kinds.append("carry_absent")
        elif incoming and not comparable:
            kinds.append("carry_check")
        elif incoming and missing:
            kinds.append("carry_both" if diff else "carry_lost")
        elif incoming and diff and shared and not originals:
            kinds.append("carry_base")
        elif diff:
            kinds.append("carry_qty")
        if changes:
            kinds.append("carry_lot")
        if bad:
            kinds.append("carry_alloc")
        if not kinds:
            continue
        evidence = []
        for r in outgoing:
            l = r["lot"]
            state = ("Kod yok" if not l else "Ortak kod" if generic(l) else "Pozitif bakiye yok" if l not in originals
                     else "Açılış yok" if not incoming else "İz yok" if l in missing else "Miktar farklı" if l in changes
                     else "Birim farklı" if not comparable else "Korundu")
            evidence.append([l,r["wh"],amount(r["qty"]),r["sl"],state])
        finding = dict(item=j,code=after.get("code") or before.get("code") or f"#{abs(j)}", oldcode=before.get("code"),
            title=after.get("title") or before.get("title"), unit=after.get("unit") or before.get("unit"),
            oldunit=before.get("unit"), method=method, opening=total, closing=initial, delta=diff,
            missing=len(missing), original=len(originals), bad=bad, shared=shared, entries=entries, lots=evidence,
            changed=[[l,amount(base[l]),amount(target[l]),amount(target[l]-base[l])] for l in sorted(changes)],
            stock_gap=bool(before.get("track")==1 and amount(sum(base.values())-initial)))
        for kind in kinds:
            results[kind].append(finding)
    return results


def period_key(row):
    return row["firm"], row["period"]


def find_source(row, periods, sources):
    day = (date.fromisoformat(row["beg"]) - timedelta(days=1)).isoformat()
    eligible = [r for r in periods if r["finish"] == day]
    for candidates in (
        [r for r in eligible if period_key(r) in row.get("peers", ())],
        [r for r in eligible if r["firm"] == row["firm"]],
        [r for r in eligible if r["firm"] == sources.get(row["firm"])],
    ):
        if candidates:
            return period_key(candidates[0]) if len(candidates) == 1 else None


def label(scope):
    return "%s/%s" % scope if scope else ""


def scan(fetch, periods):
    try:
        sources = {r["firm"]:r["src"] for r in fetch(
            "SELECT NR firm,YTLSOURCEFIRM src FROM L_CAPIFIRM WHERE YTLSOURCEFIRM>0", ())}
    except Exception:
        sources = {}
    scans = []
    for row in periods:
        scope = period_key(row)
        report = dict(target=label(scope),source="",docs=None,checked=None,rows=[],status="Hata")
        scans.append(report)
        try:
            prior = find_source(row, periods, sources)
            report["source"] = label(prior)
            lines = opening(fetch, scope)
            report["docs"] = len({t["fid"] for t in lines})
            report["checked"] = len({t["lid"] for t in lines})
            if not lines or not prior:
                report["status"] = "Devir yok" if not lines else "Kaynak belirsiz"
                continue
            groups = compare(catalog(fetch, prior), catalog(fetch, scope), *closing(fetch, prior), lines)
            unique = {}
            for kind, findings in groups.items():
                for finding in findings:
                    item = finding["item"]
                    unique.setdefault(item, finding).setdefault("rules", []).append(kind)
            report.update(status="Karşılaştırıldı",rows=list(unique.values()))
        except Exception:
            # SQL bağlantı ve sunucu ayrıntılarını tarayıcıya taşımayın.
            report["status"] = "Hata"
    return scans


class Audit:
    """Tek iş parçacığında tarar. Tamamlanan turu tek adımda değiştirir."""
    def __init__(self, fetch, periods):
        self.fetch, self.periods = fetch, periods
        self.stop = threading.Event()
        self.result = dict(stamp=None, scans=[])

    def run(self):
        import json
        while not self.stop.is_set():
            try:
                scans = scan(self.fetch, self.periods)
                payload = dict(stamp=datetime.now().isoformat(timespec="seconds"), scans=scans)
                data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",",":")).encode()
                self.result = dict(stamp=payload["stamp"], data=data)
            except Exception:
                self.result = dict(stamp=None, error=True)
            self.stop.wait(1800)

    def start(self):
        threading.Thread(target=self.run, daemon=True, name="lot-audit").start()

    def read(self, stamp):
        current = self.result
        if not current.get("data"):
            return current
        if stamp == current["stamp"]:
            return dict(unchanged=True)
        return current["data"]
