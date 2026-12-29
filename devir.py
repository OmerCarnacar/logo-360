"""İsteğe bağlı SQL okuyucusu. Yalnız kullanıcının bilgisayarında çalışır."""
import argparse
import json
from pathlib import Path
import time


def number(label, upper):
    value = int(input(label))
    if not 1 <= value <= upper:
        raise ValueError("Numarayı kontrol edin.")
    return value


def read(cn, firm, period, opening):
    stem = f"LG_{firm:03d}"
    p = f"{stem}_{period:02d}"
    v = f"LV_{firm:03d}_{period:02d}"

    def query(sql, *parameters):
        if not sql.lstrip().upper().startswith("SELECT "):
            raise ValueError("Sadece okuma sorgusu çalıştırılabilir.")
        cur = cn.cursor()
        try:
            cur.execute(sql, *parameters)
            yield from cur
        finally:
            cur.close()

    for kind, card, lines, ref, condition in [
        ("CARI", "CLCARD", "CLFLINE", "CLIENTREF", "TRCODE=14"),
        ("KASA", "KSCARD", "KSLINES", "CARDREF", "TRCODE IN (71,72)"),
        ("BANKA", "BANKACC", "BNFLINE", "BNACCREF", "TRCODE=5"),
    ]:
        flt = " AND t." + condition if opening else ""
        sql = f"""SELECT c.CODE, SUM(CASE WHEN t.SIGN=0 THEN t.AMOUNT ELSE -t.AMOUNT END)
          FROM {p}_{lines} t JOIN {stem}_{card} c ON c.LOGICALREF=t.{ref}
          WHERE t.CANCELLED=0{flt} GROUP BY c.CODE"""
        for code, balance in query(sql):
            if abs(balance or 0) > 0.000001:
                yield [kind,code,"","","TL",float(balance)]

    items = f"{stem}_ITEMS"
    unit = f"LEFT JOIN {stem}_UNITSETL u ON u.UNITSETREF=i.UNITSETREF AND u.MAINUNIT=1"
    if opening:
        sql = f"""SELECT i.CODE,t.SOURCEINDEX,u.CODE,
            SUM(t.AMOUNT * CASE WHEN t.UINFO1>0 THEN t.UINFO2*1.0/t.UINFO1 ELSE 1 END
                * CASE WHEN t.IOCODE IN (3,4) THEN -1 ELSE 1 END)
            FROM {p}_STLINE t JOIN {items} i ON i.LOGICALREF=t.STOCKREF {unit}
            WHERE t.TRCODE=14 AND t.CANCELLED=0 AND t.LINETYPE=0
            GROUP BY i.CODE,t.SOURCEINDEX,u.CODE"""
    else:
        sql = f"""SELECT i.CODE,t.INVENNO,u.CODE,SUM(t.ONHAND)
            FROM {v}_GNTOTST t JOIN {items} i ON i.LOGICALREF=t.STOCKREF {unit}
            WHERE t.INVENNO<>-1 GROUP BY i.CODE,t.INVENNO,u.CODE"""
    for code, wh, u, qty in query(sql):
        if abs(qty or 0)>0.000001:
            yield ["STOK",code,wh,"",u or "?",float(qty)]

    field = ("CASE WHEN t.IOCODE IN (3,4) THEN -t.MAINAMOUNT ELSE t.MAINAMOUNT END"
             if opening else "t.REMAMOUNT")
    flt = "t.FICHETYPE=14" if opening else "t.IOCODE IN (1,2) AND t.REMAMOUNT<>0"
    sql = f"""SELECT i.CODE,t.INVENNO,s.CODE,u.CODE,SUM({field})
        FROM {p}_SLTRANS t JOIN {items} i ON i.LOGICALREF=t.ITEMREF {unit}
        LEFT JOIN {p}_SERILOTN s ON s.LOGICALREF=t.SLREF
        WHERE t.CANCELLED=0 AND i.TRACKTYPE=1 AND t.INVENNO<>-1 AND {flt}
        GROUP BY i.CODE,t.INVENNO,s.CODE,u.CODE HAVING ABS(SUM({field}))>0.000001"""
    for code, wh, lot, u, qty in query(sql):
        if not lot:
            raise ValueError("Kod bilgisi olmayan lot bulundu. Önce kaynak veriyi doğrulayın.")
        yield ["LOT",code,wh,lot,u or "?",float(qty)]

    whs = [r[0] for r in query("SELECT NR FROM L_CAPIWHOUSE WHERE FIRMNR=?",firm)]
    masks = {(t,i,page):blob for t,i,page,blob in query(
        """SELECT TYP,ID,ITEM,RIGHTS FROM L_CAPIRIGHT
        WHERE (TYP IN (33,63) AND OWNER=0) OR (TYP IN (36,43,44,66,73,74) AND OWNER=?)""",firm)}

    def state(t,i,x):
        page,pos = divmod(x,1024)
        blob = masks.get((t,i,page+1))
        if not blob or pos//4 >= len(blob):
            return "?"
        return "og-+"[(blob[pos//4] >> (6-2*(pos%4))) & 3]

    for kind, table, base in [("KULLANICI","L_CAPIUSER",60),("GRUP","L_CAPIGROUP",30)]:
        for (i,) in query(f"SELECT NR FROM {table}"):
            for wh in whs:
                signs = state(base+3,i,firm)+''.join(state(base+k,i,wh) for k in (6,13,14))
                yield [kind,i,wh,"","",signs]


def anonymize(batches):
    # Her iki taraf aynı sözlüğü kullanır. Gerçek adlar ve kaynak anahtarlar çıktıya girmez.
    aliases = {}

    def alias(t,x):
        key = (t,str(x))
        if key not in aliases:
            aliases[key] = f"DEMO-{t}-{len(aliases)+1:05d}"
        return aliases[key]

    def convert(row):
        t,c,w,l,u,v = row
        return [t,alias("M" if t in ("STOK","LOT") else t,c),
                alias("A",w) if w!="" else "",alias("L",l) if l else "",u,v]

    return [[convert(row) for row in batch] for batch in batches]


def report(batches=None, docs=None):
    source = Path(__file__).with_name("index.html").read_text("utf-8")
    assets = Path(__file__).parent / "docs"
    source = source.replace('<link rel="stylesheet" href="docs/audit.css">',
                            "<style>"+(assets/"audit.css").read_text("utf-8")+"</style>")
    source = source.replace('<script src="docs/audit.js"></script>',
                            "<script>"+(assets/"audit.js").read_text("utf-8")+"</script>")
    for name in ("xlsx.js", "plans.js", "documents.js"):
        script = Path(__file__).with_name(name).read_text("utf-8")
        source = source.replace(f'<script src="{name}"></script>', "<script>"+script+"</script>")
    key = "embeddedDocs" if docs is not None else "embedded"
    payload = json.dumps(docs if docs is not None else anonymize(batches),
                         allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    return source.replace(f"const {key}=null;", f"const {key}="+payload+";",1)


def read_docs(cn, firm, period, kind, first, last, page=0, search="", field="no", status=""):
    from documents import documents

    def fetch(sql, params):
        cur = cn.cursor()
        try:
            cur.execute(sql, params)
            cols = [c[0] for c in cur.description]
            return [dict(zip(cols,row)) for row in cur]
        finally:
            cur.close()

    return documents(fetch, firm, period, kind, first, last, page, search, status, field)


def main():
    import pyodbc

    parser = argparse.ArgumentParser()
    parser.add_argument("--izle",action="store_true",help="Her 30 dakikada yeniden oku")
    parser.add_argument("--belge", choices=["talep","alis","satis","acik","irsaliye","fatura","fis"])
    parser.add_argument("--sayfa",type=int,default=0,help="Yalnız belirli bir sayfa (1 ve üzeri, 60 fiş)")
    parser.add_argument("--ara",default="",help="Fiş no, cari veya malzeme kodu")
    parser.add_argument("--alan",choices=["no","customer","item"],default="no")
    parser.add_argument("--acik",action="store_true",help="Yalnız açık talepler ve siparişler")
    args = parser.parse_args()
    if not args.belge and (args.sayfa or args.ara or args.acik):
        parser.error("Önce --belge ile tür seçin.")
    if args.acik and args.belge not in ("talep","alis","satis"):
        parser.error("--acik yalnız talep, alis ve satis ile kullanılır.")
    dsn = input("Windows kimlik doğrulamalı, salt okunur ODBC DSN adı: ").strip()
    if not dsn or any(c in dsn for c in ";{}\r\n"):
        raise ValueError("DSN adını kontrol edin.")
    if args.belge:
        keys = [(number("Firma no: ",999),number("Dönem no: ",99))]
        first = input("Başlangıç (YYYY-AA-GG): ").strip()
        last = input("Bitiş (YYYY-AA-GG): ").strip()
    else:
        keys = [(number(f"DEMO {side} firma no: ",999),number(f"DEMO {side} dönem no: ",99))
            for side in ("A","B")]
    if not args.belge and keys[0]==keys[1]:
        raise ValueError("İki farklı dönem seçin.")
    directory = Path.home()/"LOGO360Rapor"
    directory.mkdir(exist_ok=True)
    suffix = f"-s{args.sayfa}" if args.sayfa else ""
    out = directory/(f"DEMO-{args.belge}{suffix}.html" if args.belge else "DEMO-yerel.html")
    while True:
        print("LOGO 360 · Okunuyor…", flush=True)
        started = time.perf_counter()
        cn = pyodbc.connect(f"DSN={dsn};Trusted_Connection=yes;ApplicationIntent=ReadOnly;",
                            autocommit=True,readonly=True,timeout=15)
        try:
            cn.timeout = 180
            for f,p in keys:
                if not cn.execute("SELECT NR FROM L_CAPIPERIOD WHERE FIRMNR=? AND NR=?",f,p).fetchone():
                    raise ValueError("Firma ve dönem eşleşmesini doğrulayın.")
            if args.belge:
                result = read_docs(cn,*keys[0],args.belge,first,last,args.sayfa,args.ara.strip(),
                                   args.alan,"Açık" if args.acik else "")
                rows = result["rows"] if args.sayfa else result
                html = report(docs=rows)
                if args.sayfa:
                    notice = (f"Yalnız {args.sayfa}. sayfa yüklendi. Bu sayfada {len(rows)} fiş var. "
                              "Excel sadece bu sayfadaki fişleri içerir.")
                    if rows:
                        notice += f" Sorgudaki toplam fiş sayısı {result['total']}."
                    print(notice)
                    html = html.replace('<section id="docs">',f'<aside>{notice}</aside><section id="docs">',1)
            else:
                html = report([read(cn,*k,opening=bool(j)) for j,k in enumerate(keys)])
        finally:
            cn.close()
        tmp = out.with_suffix(".tmp")
        tmp.write_text(html,"utf-8")
        tmp.replace(out)
        print(f"{time.perf_counter()-started:.2f} saniyede tamamlandı.")
        print("Rapor hazır. Kullanıcı klasöründe LOGO360Rapor /",out.name)
        if not args.izle:
            break
        print("30 dakika sonra yenilenecek. Durdurmak için Ctrl+C.")
        time.sleep(1800)


if __name__ == "__main__":
    try:
        main()
    except ImportError:
        raise SystemExit("Önce python -m pip install pyodbc çalıştırın.")
    except ValueError as exc:
        raise SystemExit(str(exc))
    except KeyboardInterrupt:
        pass
    except Exception:
        raise SystemExit("Rapor güncellenemedi. DSN, okuma izinleri, sürüm ve dönem tablolarını kontrol edin.")

