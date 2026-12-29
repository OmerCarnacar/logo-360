"""Salt okunur dönem belge listeleri. Fiş ve satır birleştirmeleri referans bazlıdır."""
from datetime import date, timedelta


def documents(fetch, firm, period, kind, first, last, page=0, search="", status="", field="no", summary=False, record=0, wh=-1):
    if kind in ("iz","devirlot"):
        return _trace_list(fetch,firm,period,first,last,page,search,field,wh,kind=="devirlot")
    if kind in PRODUCTION:
        return _production(fetch,firm,period,kind,first,last,page,search,wh)
    if kind=="ambarlar":
        _prefix(firm,period)
        return fetch("SELECT NR nr,NAME title FROM L_CAPIWHOUSE WITH (READCOMMITTED) WHERE FIRMNR=? AND NR>=0 ORDER BY NR",(firm,))
    if kind in ("stok","lot"):
        return _inventory(fetch,firm,period,kind,first,last,page,search,status,wh)
    if kind in CARDS:
        return cards(fetch,firm,period,kind,first,last,page,search,record)
    if kind not in ('talep','alis','satis','acik','irsaliye','fatura','fis'):
        raise ValueError("Belge türünü seçin.")
    if type(firm) is not int or type(period) is not int or not 1 <= firm <= 999 or not 1 <= period <= 99:
        raise ValueError("Firma veya dönem geçersiz.")
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if start > end or end == date.max or (end-start).days >= 366:
        raise ValueError("En fazla bir yıllık aralık seçin.")
    f = f'LG_{firm:03d}'
    p = f'{f}_{period:02d}'
    where = "h.DATE_>=? AND h.DATE_<?"
    joins = ""
    link = "NULL"
    ref = "l.STOCKREF"
    value = "l.LINENET"
    total = "h.NETTOTAL"
    client = "c.CODE"
    due = shipped = void = left = "NULL"
    state = "N'Kayıtlı'"
    code = "h.TRCODE"
    extra = ""
    order = "l.LOGICALREF"
    if kind == "talep":
        head, lines, key = "DEMANDFICHE","DEMANDLINE","DEMANDFICHEREF"
        ref = "l.ITEMREF"
        value = total = client = code = "NULL"
        due, shipped, void = "l.PROCUREDATE","l.MEETAMNT","l.CANCAMOUNT"
        left = "CASE WHEN h.STATUS IN (0,1,2) AND l.STATUS IN (0,1,2) AND l.AMOUNT-l.MEETAMNT-l.CANCAMOUNT>0.0001 THEN l.AMOUNT-l.MEETAMNT-l.CANCAMOUNT ELSE 0 END"
        code = "h.STATUS"
        order = "l.LINENO_"
    else:
        joins = f"LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=h.CLIENTREF "
        where += " AND h.CANCELLED=0"
        if kind in ('alis','satis'):
            head,lines,key = 'ORFICHE','ORFLINE','ORDFICHEREF'
            where += " AND h.TRCODE="+('2' if kind=='alis' else '1')
            due, shipped = "l.DUEDATE","l.SHIPPEDAMOUNT"
            extra = "AND l.CANCELLED=0 AND l.LINETYPE IN (0,4)"
            left = "CASE WHEN l.CLOSED=0 AND l.AMOUNT-l.SHIPPEDAMOUNT>0.0001 THEN l.AMOUNT-l.SHIPPEDAMOUNT ELSE 0 END"
            order = "l.LINENO_"
        else:
            head,lines,key = 'STFICHE','STLINE','STFICHEREF'
            extra = "AND l.CANCELLED=0 AND l.LINETYPE IN (0,1,4,5,6,8,9)"
            if kind=='fatura':
                head,key = 'INVOICE','INVOICEREF'
                joins += f"LEFT JOIN {p}_STFICHE b ON b.LOGICALREF=l.STFICHEREF AND b.CANCELLED=0 "
                link = "b.FICHENO"
            elif kind=='fis':
                where += " AND h.TRCODE NOT IN (1,2,3,6,7,8) AND (h.TRCODE NOT IN (11,12,13) OR h.PRODSTAT=0)"
            else:
                where += " AND h.TRCODE IN (1,2,3,6,7,8)"
                if kind=='acik':
                    where += " AND h.BILLED=0 AND h.INVOICEREF=0"
                joins += f"LEFT JOIN {p}_INVOICE b ON b.LOGICALREF=h.INVOICEREF AND b.CANCELLED=0 "
                link = "b.FICHENO"
                state = """CASE WHEN h.BILLED=0 AND h.INVOICEREF=0 THEN N'Faturalanmamış'
                  WHEN b.LOGICALREF IS NOT NULL AND h.BILLED=1 THEN N'Faturalı' ELSE N'Bağlantıyı inceleyin' END"""
    item = "i.CODE"
    if kind!='talep':
        joins += f"LEFT JOIN {f}_SRVCARD v ON v.LOGICALREF=l.STOCKREF AND l.LINETYPE=4 "
        item = "CASE WHEN l.LINETYPE=4 THEN v.CODE ELSE i.CODE END"
    if type(page) is not int or not 0 <= page <= 1000000 or len(search)>120:
        raise ValueError("Sayfa veya arama değeri geçersiz.")
    params = [start,end+timedelta(days=1)]
    if record:
        if type(record) is not int or record<1 or record>2147483647:
            raise ValueError("Geçersiz fiş referansı.")
        where += " AND h.LOGICALREF=?"
        params.append(record)
    if search:
        tests = ["CHARINDEX(?,h.FICHENO)>0","CHARINDEX(?,CONVERT(varchar(20),h.LOGICALREF))>0"]
        if kind != 'talep':
            tests.append(f"EXISTS(SELECT 1 FROM {f}_CLCARD cc WHERE cc.LOGICALREF=h.CLIENTREF AND CHARINDEX(?,cc.CODE)>0)")
        tests.append(f"""EXISTS(SELECT 1 FROM {p}_{lines} l WITH (READCOMMITTED)
            JOIN {f}_ITEMS i ON i.LOGICALREF={ref} WHERE l.{key}=h.LOGICALREF {extra}
            {"AND l.LINETYPE<>4" if kind!="talep" else ""} AND CHARINDEX(?,i.CODE)>0)""")
        if kind != 'talep':
            tests.append(f"""EXISTS(SELECT 1 FROM {p}_{lines} l WITH (READCOMMITTED)
                JOIN {f}_SRVCARD sv ON sv.LOGICALREF=l.STOCKREF WHERE l.{key}=h.LOGICALREF
                {extra} AND l.LINETYPE=4 AND CHARINDEX(?,sv.CODE)>0)""")
        if field=="no":
            tests = tests[:2]
        elif field=="customer" and kind!="talep":
            tests = tests[2:3]
        elif field=="item":
            tests = tests[2 if kind=="talep" else 3:]
        else:
            raise ValueError("Arama alanını kontrol edin.")
        where += " AND ("+" OR ".join(tests)+")"
        params.extend([search]*len(tests))
    if status:
        if kind in ("talep","alis","satis") and status in ("Açık","Açık miktar yok"):
            negate = "" if status=="Açık" else "NOT"
            where += f""" AND {negate} EXISTS(SELECT 1 FROM {p}_{lines} l WITH (READCOMMITTED)
                       WHERE l.{key}=h.LOGICALREF {extra} AND ({left})>0)"""
        elif kind in ("acik","irsaliye") and status in ("Faturalı","Faturalanmamış","Bağlantıyı inceleyin"):
            where += f""" AND (SELECT {state} FROM (SELECT 1 dummy) a
                       LEFT JOIN {p}_INVOICE b ON b.LOGICALREF=h.INVOICEREF AND b.CANCELLED=0)=?"""
            params.append(status)
        elif status!="Kayıtlı" or kind not in ("fis","fatura"):
            raise ValueError("Durum seçimini kontrol edin.")
    if page:
        # Fişlerin sadece anahtarlarını sayfala, ardından seçilen fişlerin tüm kalemlerini getir.
        ids = fetch(f"""SELECT h.LOGICALREF rid,COUNT(*) OVER() n
            FROM {p}_{head} h WITH (READCOMMITTED) WHERE {where}
            ORDER BY h.DATE_ DESC,h.LOGICALREF DESC OFFSET {(page-1)*60} ROWS
            FETCH NEXT 60 ROWS ONLY OPTION(MAXDOP 2, RECOMPILE)""",tuple(params))
        if not ids:
            return {"rows":[],"page":page,"total":0}
        where = "h.LOGICALREF IN (" + ",".join("?" for _ in ids) + ") AND " + where
        params = [r["rid"] for r in ids] + params
    if summary and page and kind=="fis":
        counts = fetch(f"""SELECT l.{key} rid,COUNT(*) n FROM {p}_{lines} l WITH (READCOMMITTED)
            WHERE l.{key} IN ({",".join("?" for _ in ids)}) {extra} GROUP BY l.{key}
            OPTION(MAXDOP 2, RECOMPILE)""", tuple(r["rid"] for r in ids))
        by_id = {r["rid"]: r["n"] for r in counts}
        rows = fetch(f"""SELECT h.LOGICALREF rid,h.FICHENO doc,CONVERT(varchar(10),h.DATE_,23) dt,
            {code} typ,{client} customer,{total} amount
            FROM {p}_{head} h WITH (READCOMMITTED)
            LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=h.CLIENTREF
            WHERE {where} ORDER BY h.DATE_ DESC,h.LOGICALREF DESC OPTION(MAXDOP 2, RECOMPILE)""",tuple(params))
        return {"rows":[dict(kind=kind, ref=r["rid"], no=r["doc"], date=r["dt"],
            typ=r["typ"],customer=r["customer"],amount=float(r["amount"]) if r["amount"] is not None else None,
            status="Kayıtlı",links=[],lineCount=by_id.get(r["rid"],0),lines=None) for r in rows],
            "page":page,"total":ids[0]["n"]}
    more = ""
    if record:
        name = "i.NAME" if kind=="talep" else "CASE WHEN l.LINETYPE=4 THEN v.DEFINITION_ ELSE i.NAME END"
        customer_name = "NULL" if kind=="talep" else "c.DEFINITION_"
        dest = "h.DESTINDEX" if head=="STFICHE" else "NULL"
        more = f"{name} itemname,{customer_name} customername,h.SOURCEINDEX wh,{dest} dest,l.SOURCEINDEX linewh,l.PRICE price,"
    sql = f"""SELECT TOP (50001) {more} h.LOGICALREF rid,h.FICHENO doc,CONVERT(varchar(10),h.DATE_,23) dt,
       {code} typ,{client} customer,{state} stat,{link} related,{total} amount,
       l.LOGICALREF lid,{item} item,u.CODE unit,l.AMOUNT qty,{shipped} done,
       {void} voidqty,{left} pending,{value} net,CONVERT(varchar(10),{due},23) due
       FROM {p}_{head} h WITH (READCOMMITTED)
       LEFT JOIN {p}_{lines} l WITH (READCOMMITTED) ON l.{key}=h.LOGICALREF {extra}
       {joins}
       LEFT JOIN {f}_ITEMS i ON i.LOGICALREF={ref}
       LEFT JOIN {f}_UNITSETL u ON u.LOGICALREF=l.UOMREF
       WHERE {where} ORDER BY h.DATE_ DESC,h.LOGICALREF DESC,{order} OPTION(MAXDOP 2, RECOMPILE)"""
    rows = fetch(sql, tuple(params))
    if len(rows)>50000:
        raise ValueError("50.000 satır aşıldı. Tarih aralığını daraltın.")
    result = {}
    def number(x):
        return float(x) if x is not None else None
    for r in rows:
        if r['rid'] not in result:
            result[r['rid']] = dict(kind=kind,ref=r['rid'],no=r['doc'],date=r['dt'],
                typ=r['typ'],customer=r['customer'],amount=number(r['amount']),status=r['stat'],links=[],lines=[])
            if record:
                result[r['rid']].update(ids=[],warehouse=r["wh"],dest=r["dest"],customerName=r["customername"])
        doc = result[r['rid']]
        if r['related'] and r['related'] not in doc['links']:
            doc['links'].append(r['related'])
        if r['lid'] is not None:
            doc['lines'].append([r['item'],r['unit'],number(r['qty']),number(r['done']),number(r['voidqty']),
                                 number(r['pending']),number(r['net']),r['due'],r['related']])
            if record:
                doc["ids"].append(r["lid"])
                doc["lines"][-1].extend([r["itemname"],r["linewh"],number(r["price"])])
    for doc in result.values():
        if kind in ('talep','satis','alis'):
            doc['status'] = 'Açık' if any(l[5] for l in doc['lines']) else 'Açık miktar yok'
    if page:
        return {"rows":list(result.values()),"page":page,"total":ids[0]["n"]}
    return list(result.values())


CARDS = ("cari","kasa","banka","cek","senet","hesap","hizmet")
HEADS = {"talep":"DEMANDFICHE","alis":"ORFICHE","satis":"ORFICHE","fatura":"INVOICE",
         "acik":"STFICHE","irsaliye":"STFICHE","fis":"STFICHE"}
ST_TYPES = "1,2,3,6,7,8"


def _prefix(firm, period):
    if type(firm) is not int or type(period) is not int or not 1<=firm<=999 or not 1<=period<=99:
        raise ValueError("Firma ve dönem seçin.")
    f = f"LG_{firm:03d}"
    return f, f"{f}_{period:02d}"


def _links(fetch,p,kind,rid):
    """Bağlantı anahtarı belge türü ve referanstır. Belge numarası sadece etikettir."""
    edges = []
    def edge(table,typ,source):
        check = "" if table=="DEMANDFICHE" else " AND t.CANCELLED=0"
        if table=="ORFICHE":
            check += " AND t.TRCODE IN (1,2)"
        edges.append(f"""SELECT DISTINCT {typ} kind,t.LOGICALREF rid,t.FICHENO doc,
            CONVERT(varchar(10),t.DATE_,23) dt FROM {source.replace('$',p)}
            JOIN {p}_{table} t WITH (READCOMMITTED) ON t.LOGICALREF=x.target
            WHERE t.LOGICALREF>0{check}""")
    order = "CASE WHEN t.TRCODE=1 THEN 'satis' ELSE 'alis' END"
    stock = f"CASE WHEN t.TRCODE IN ({ST_TYPES}) THEN 'irsaliye' ELSE 'fis' END"
    if kind=="talep":
        edge("ORFICHE",order,"""(SELECT l.ORDFICHEREF target FROM $_ORFLINE l WITH (READCOMMITTED)
            JOIN $_DEMANDLINE d ON d.LOGICALREF=l.DEMTRANSREF AND d.DEMANDFICHEREF=l.DEMFICHEREF
            WHERE l.DEMFICHEREF=? AND l.CANCELLED=0) x""")
        edge("STFICHE",stock,"""(SELECT l.STFICHEREF target FROM $_DEMANDPEGGING g WITH (READCOMMITTED)
            JOIN $_STLINE l ON l.LOGICALREF=g.CHILDREF AND l.STOCKREF=g.ITEMREF
            WHERE g.DEMANDFICHEREF=? AND g.CHILDTYPE=3 AND l.CANCELLED=0) x""")
    elif kind in ("alis","satis"):
        edge("DEMANDFICHE","'talep'","""(SELECT d.DEMANDFICHEREF target FROM $_ORFLINE l WITH (READCOMMITTED)
            JOIN $_DEMANDLINE d ON d.LOGICALREF=l.DEMTRANSREF AND d.DEMANDFICHEREF=l.DEMFICHEREF
            WHERE l.ORDFICHEREF=? AND l.CANCELLED=0) x""")
        for table,col,typ in [("STFICHE","STFICHEREF",stock),("INVOICE","INVOICEREF","'fatura'")]:
            edge(table,typ,f"""(SELECT l.{col} target FROM $_ORFLINE o WITH (READCOMMITTED)
                JOIN $_STLINE l ON l.ORDTRANSREF=o.LOGICALREF
                WHERE o.ORDFICHEREF=? AND o.CANCELLED=0 AND l.CANCELLED=0) x""")
            edge(table,typ,f"""(SELECT l.{col} target FROM $_STLINE l WITH (READCOMMITTED)
                WHERE l.ORDFICHEREF=? AND l.ORDTRANSREF=0 AND l.CANCELLED=0) x""")
    else:
        col = "INVOICEREF" if kind=="fatura" else "STFICHEREF"
        edge("ORFICHE",order,f"""(SELECT o.ORDFICHEREF target FROM $_STLINE l WITH (READCOMMITTED)
            JOIN $_ORFLINE o ON o.LOGICALREF=l.ORDTRANSREF
            WHERE l.{col}=? AND o.CANCELLED=0 AND l.CANCELLED=0) x""")
        edge("ORFICHE",order,f"""(SELECT l.ORDFICHEREF target FROM $_STLINE l WITH (READCOMMITTED)
            WHERE l.{col}=? AND l.ORDTRANSREF=0 AND l.CANCELLED=0) x""")
        if kind=="fatura":
            edge("STFICHE",stock,"""(SELECT STFICHEREF target FROM $_STLINE WITH (READCOMMITTED)
                WHERE INVOICEREF=? AND CANCELLED=0) x""")
            edge("STFICHE",stock,"""(SELECT LOGICALREF target FROM $_STFICHE WITH (READCOMMITTED)
                WHERE INVOICEREF=? AND CANCELLED=0) x""")
        else:
            edge("INVOICE","'fatura'","""(SELECT INVOICEREF target FROM $_STFICHE WITH (READCOMMITTED)
                WHERE LOGICALREF=?) x""")
            edge("INVOICE","'fatura'","""(SELECT INVOICEREF target FROM $_STLINE WITH (READCOMMITTED)
                WHERE STFICHEREF=? AND CANCELLED=0) x""")
            edge("DEMANDFICHE","'talep'","""(SELECT g.DEMANDFICHEREF target FROM $_STLINE l WITH (READCOMMITTED)
                JOIN $_DEMANDPEGGING g ON g.CHILDREF=l.LOGICALREF AND l.STOCKREF=g.ITEMREF
                WHERE l.STFICHEREF=? AND l.CANCELLED=0 AND g.CHILDTYPE=3) x""")
    sql=" UNION ".join(edges)+" ORDER BY dt,kind,rid OPTION(MAXDOP 2, RECOMPILE)"
    return [dict(kind=r["kind"],ref=r["rid"],no=r["doc"],date=r["dt"]) for r in fetch(sql,(rid,)*len(edges))]


def detail(fetch,firm,period,kind,record,first,last,movement=1,wh=-1,lot=0,periods=None):
    f,p=_prefix(firm,period)
    if type(record) is not int or not 1<=record<=2147483647:
        raise ValueError("Geçersiz referans.")
    if kind=="devirlot":
        return _bridge(fetch,firm,period,record,periods or [])
    if kind=="iz":
        return _trace(fetch,firm,period,record)
    if kind in PRODUCTION:
        return _production(fetch,firm,period,kind,first,last,record=record,movement=movement)
    if kind in STOCK:
        return _inventory(fetch,firm,period,kind,first,last,wh=wh,lot=lot,record=record,movement=movement)
    if kind in VOUCHERS:
        return _voucher(fetch,f,p,kind,record)
    if kind in CARDS:
        return cards(fetch,firm,period,kind,first,last,record=record,movement=movement)
    if kind not in HEADS:
        raise ValueError("Belge türü geçersiz.")
    dates=fetch(f"SELECT CONVERT(varchar(10),DATE_,23) dt FROM {p}_{HEADS[kind]} WITH (READCOMMITTED) WHERE LOGICALREF=?",(record,))
    if not dates or not dates[0]["dt"]:
        raise ValueError("Belge bulunamadı.")
    dt=dates[0]["dt"]
    rows=documents(fetch,firm,period,kind,dt,dt,record=record)
    if not rows:
        raise ValueError("Belge bulunamadı veya iptal edilmiş.")
    d=rows[0]
    d["related"]=_links(fetch,p,kind,record)
    d["links"]=[x["no"] for x in d["related"]]
    lots={}
    trace={}
    if kind not in ("talep","alis","satis"):
        key="INVOICEREF" if kind=="fatura" else "STFICHEREF"
        for r in fetch(f"""SELECT l.LOGICALREF lid,n.CODE lot,n.LOGICALREF sl,m.CODE code,t.AMOUNT qty,u.CODE unit,t.INVENNO wh
            FROM {p}_STLINE l WITH (READCOMMITTED)
            JOIN {p}_SLTRANS t WITH (READCOMMITTED) ON t.STTRANSREF=l.LOGICALREF AND t.CANCELLED=0
            JOIN {p}_SERILOTN n ON n.LOGICALREF=t.SLREF AND n.ITEMREF=t.ITEMREF
            LEFT JOIN {f}_UNITSETL u ON u.LOGICALREF=t.UOMREF
            LEFT JOIN {f}_ITEMS m ON m.LOGICALREF=t.ITEMREF AND m.TRACKTYPE=1
            WHERE l.{key}=? AND l.CANCELLED=0 AND t.LPRODSTAT=0 AND t.ITEMREF=l.STOCKREF ORDER BY l.LOGICALREF,t.LOGICALREF OPTION(MAXDOP 2, RECOMPILE)""",(record,)):
            if r.get("code") and r.get("sl"):
                trace[r["sl"]]=dict(kind="iz",ref=r["sl"],no=(r["code"] or "")+" · "+(r["lot"] or ""))
            lots.setdefault(r["lid"],[]).append(f"{r['lot']} · {float(r['qty'] or 0):g} {r['unit'] or ''} (Ambar {r['wh']})")
    d["trace"]=list(trace.values())
    for line,lid in zip(d["lines"],d["ids"]):
        line.append(" / ".join(lots.get(lid,[])))
    return d


CS_TYPES={1:"Müşteri çeki",2:"Müşteri senedi",3:"Kendi çekimiz",4:"Borç senedimiz"}
CS_STATES={1:"Portföyde",2:"Ciro edildi",3:"Teminatta",4:"Bankada tahsilde",5:"Protestolu tahsilde",
           6:"İade",7:"Protestolu",8:"Tahsil edildi",9:"Kendi çekimiz",10:"Borç senedimiz",
           11:"Karşılıksız",12:"Tahsil edilemiyor"}


def cards(fetch,firm,period,kind,first,last,page=0,search="",record=0,movement=1):
    if type(movement) is not int or not 1<=movement<=1000000:
        raise ValueError("Hareket sayfası geçersiz.")
    f,p=_prefix(firm,period)
    start,end=date.fromisoformat(first),date.fromisoformat(last)
    if start>end or end==date.max or len(search)>120 or type(page) is not int or not 0<=page<=1000000:
        raise ValueError("Tarih, arama veya sayfa geçersiz.")
    if kind not in CARDS or type(record) is not int or not 0<=record<=2147483647:
        raise ValueError("Kart seçimini kontrol edin.")
    until=end+timedelta(days=1)
    if kind in MONEY:
        return _money_cards(fetch,f,p,kind,start,until,page,search,record,movement)
    instrument=kind in ("cek","senet")
    where="c.LOGICALREF>0"
    params=[]
    if instrument:
        docs="1,3" if kind=="cek" else "2,4"
        where+=f" AND c.DOC IN ({docs}) AND c.CANCELLED=0"
        if not record:
            where+=" AND c.DUEDATE>=? AND c.DUEDATE<?"
            params.extend([start,until])
        columns=["Portföy no","Seri no","Tür","Vade","Durum","Tutar (TL)","Banka"]
        source=f"{p}_CSCARD c WITH (READCOMMITTED)"
        fields="""c.PORTFOYNO code,c.SERINO serial,c.DOC typ,c.CURRSTAT stat,c.AMOUNT amount,
                  CONVERT(varchar(10),c.DUEDATE,23) due,c.BANKNAME bank"""
        lookup=["c.PORTFOYNO","c.SERINO","c.BANKNAME"]
        sort="c.DUEDATE,c.LOGICALREF"
    else:
        lookup=["c.CODE","c.DEFINITION_"]
        sort="c.CODE,c.LOGICALREF"
        fields="c.CODE code,c.DEFINITION_ title,c.ACTIVE inactive"
        if kind=="hizmet":
            source=f"""{f}_SRVCARD c WITH (READCOMMITTED)
                LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=c.UNITSETREF AND u.MAINUNIT=1"""
            fields+=",c.CARDTYPE typ,u.CODE unit,c.VAT vat"
            columns=["Hizmet kodu","Açıklama","Kart türü","Ana birim","KDV (%)","Durum"]
        else:
            ledger=kind=="hesap"
            table="EMUHACC" if ledger else "CLCARD"
            tr="EMFLINE" if ledger else "CLFLINE"
            key="ACCOUNTREF" if ledger else "CLIENTREF"
            debit="t.DEBIT" if ledger else "CASE WHEN t.SIGN=0 THEN t.AMOUNT ELSE 0 END"
            credit="t.CREDIT" if ledger else "CASE WHEN t.SIGN=1 THEN t.AMOUNT ELSE 0 END"
            fields+=",a.dr,a.cr"+(",c.LEVEL_ lvl,c.SUBACCOUNTS subs" if ledger else "")
            source=f"""{f}_{table} c WITH (READCOMMITTED) LEFT JOIN
                (SELECT t.{key} card,SUM(CONVERT(decimal(29,6),{debit})) dr,
                 SUM(CONVERT(decimal(29,6),{credit})) cr
                 FROM {p}_{tr} t WITH (READCOMMITTED)
                 WHERE t.CANCELLED=0 AND t.DATE_<? GROUP BY t.{key}) a ON a.card=c.LOGICALREF"""
            params.append(until)
            columns=["Hesap kodu" if ledger else "Cari kodu","Açıklama","Borç (TL)","Alacak (TL)",
                     "Bakiye (TL)","Bakiye yönü","Durum"]+(["Seviye","Alt hesap"] if ledger else [])
    if record:
        where+=" AND c.LOGICALREF=?"
        params.append(record)
    if search:
        where+=" AND ("+" OR ".join(f"CHARINDEX(?,{k})>0" for k in lookup)+")"
        params.extend([search]*len(lookup))
    paging=f" OFFSET {(page-1)*60} ROWS FETCH NEXT 60 ROWS ONLY" if page else ""
    rows=fetch(f"""SELECT c.LOGICALREF rid,{fields},COUNT(*) OVER() matches
        FROM {source} WHERE {where} ORDER BY {sort}{paging} OPTION(MAXDOP 2, RECOMPILE)""",tuple(params))
    data=[]
    for r in rows:
        if not r["code"]:
            r["code"]=f"Kodsuz (ref. {r['rid']})"
        if instrument:
            values=[r["code"],r["serial"],CS_TYPES[r["typ"]],r["due"],
                    CS_STATES.get(r["stat"],"Durum kodu "+str(r["stat"])),float(r["amount"] or 0),r["bank"]]
        else:
            state={0:"Aktif",1:"Pasif"}.get(r["inactive"],"Tanımsız")
            if kind=="hizmet":
                typ={1:"Alınan hizmet",2:"Verilen hizmet"}.get(r["typ"],"Tür "+str(r["typ"]) if r["typ"] else "Tanımsız")
                values=[r["code"],r["title"],typ,r["unit"],float(r["vat"]) if r["vat"] is not None else None,state]
            else:
                dr,cr=r["dr"] or 0,r["cr"] or 0
                bal=round(dr-cr,2)
                values=[r["code"],r["title"],float(dr),float(cr),float(bal),
                        "Borç" if bal>0 else "Alacak" if bal<0 else "Dengede",state]
                if ledger:
                    values.extend([r["lvl"],r["subs"]])
        data.append(dict(kind=kind,ref=r["rid"],no=r["code"],headers=columns,values=values,lines=[],related=[],links=[]))
    if not record:
        return dict(rows=data,page=page,total=rows[0]["matches"] if rows else 0) if page else data
    if not data:
        raise ValueError("Kart bulunamadı.")
    d=data[0]
    if instrument:
        d["columns"]=["Tarih","Bordro no","Cari kodu","İşlem kodu","Durum"]
        sql=f"""SELECT CONVERT(varchar(10),t.DATE_,23) dt,r.ROLLNO doc,c.CODE customer,t.TRCODE typ,t.STATUS stat
              FROM {p}_CSTRANS t WITH (READCOMMITTED)
              LEFT JOIN {p}_CSROLL r ON r.LOGICALREF=t.ROLLREF AND r.CANCELLED=0
              LEFT JOIN {f}_CLCARD c ON t.CARDMD=5 AND c.LOGICALREF=t.CARDREF
              WHERE t.CSREF=? AND t.CANCELLED=0 ORDER BY t.DATE_,t.LOGICALREF"""
        for r in fetch(sql,(record,)):
            d["lines"].append([r["dt"],r["doc"],r["customer"],r["typ"],CS_STATES.get(r["stat"],str(r["stat"]))])
        return d
    if kind=="hizmet":
        d["columns"]=["Tarih","Fatura","Cari kodu","Miktar","Birim","Net (TL)"]
        sql=f"""SELECT COUNT(*) OVER() matches,CONVERT(varchar(10),t.DATE_,23) dt,h.FICHENO doc,c.CODE customer,
            t.AMOUNT qty,u.CODE unit,t.LINENET net,h.LOGICALREF inv
            FROM {p}_STLINE t WITH (READCOMMITTED)
            LEFT JOIN {p}_INVOICE h ON h.LOGICALREF=t.INVOICEREF AND h.CANCELLED=0
            LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=t.CLIENTREF
            LEFT JOIN {f}_UNITSETL u ON u.LOGICALREF=t.UOMREF
            WHERE t.STOCKREF=? AND t.LINETYPE=4 AND t.CANCELLED=0 AND t.DATE_>=? AND t.DATE_<?
            ORDER BY t.DATE_ DESC,t.LOGICALREF DESC"""
    else:
        d["columns"]=["Tarih","Fiş no","Modül kodu","İşlem kodu","Borç (TL)","Alacak (TL)"]
        join=(f"LEFT JOIN {p}_EMFICHE h ON h.LOGICALREF=t.ACCFICHEREF" if ledger else
              f"LEFT JOIN {p}_INVOICE h ON t.MODULENR=4 AND h.LOGICALREF=t.SOURCEFREF AND h.CANCELLED=0")
        extra=("h.FICHENO doc,h.MODULENO modnr,NULL inv" if ledger else
               "COALESCE(h.FICHENO,t.TRANNO) doc,t.MODULENR modnr,h.LOGICALREF inv")
        sql=f"""SELECT COUNT(*) OVER() matches,t.LOGICALREF rid,CONVERT(varchar(10),t.DATE_,23) dt,{extra},t.TRCODE typ,
            {debit} dr,{credit} cr FROM {p}_{tr} t WITH (READCOMMITTED) {join}
            WHERE t.{key}=? AND t.CANCELLED=0 AND t.DATE_>=? AND t.DATE_<? ORDER BY t.DATE_,t.LOGICALREF"""
    sql+=f" OFFSET {(movement-1)*200} ROWS FETCH NEXT 200 ROWS ONLY OPTION(MAXDOP 2, RECOMPILE)"
    movements=fetch(sql,(record,start,until))
    if movement>1 and not movements:
        raise ValueError("Hareketler değişti. Kartı yeniden açın.")
    d.update(movement=movement,movementCount=movements[0]["matches"] if movements else 0)
    invoices={}
    for r in movements:
        if kind=="hizmet":
            line=[r["dt"],r["doc"],r["customer"],float(r["qty"] or 0),r["unit"],float(r["net"] or 0)]
        else:
            d.setdefault("targets",[]).append(dict(kind="muhfis" if ledger else "carifis",
                                                  ref=r["rid"],no=r["doc"]))
            line=[r["dt"],r["doc"],r["modnr"],r["typ"],float(r["dr"] or 0),float(r["cr"] or 0)]
        d["lines"].append(line)
        if r["inv"]:
            invoices[r["inv"]]=dict(kind="fatura",ref=r["inv"],no=r["doc"],date=r["dt"])
    d["related"]=list(invoices.values())
    return d


# Finans hareketleri için banka fişine yalnız banka modülünden gidilir.
# Başka modüller aynı sayısal referansı kendi tablolarında kullanabilir.
MONEY = {"kasa":("KSCARD","KSLINES","CARDREF","NAME","CCURRENCY"),
         "banka":("BANKACC","BNFLINE","BNACCREF","DEFINITION_","CURRENCY")}
VOUCHERS = ("kasafis","bankafis","carifis","muhfis")


def _amount(x):
    return float(x or 0)


def _money_cards(fetch,f,p,kind,start,until,page,search,record,movement):
    card,table,key,title,currency=MONEY[kind]
    cash=kind=="kasa"
    where="c.LOGICALREF>0"
    params=[start,start,start,until]
    if record:
        where+=" AND c.LOGICALREF=?"
        params.append(record)
    if search:
        where+=f" AND (CHARINDEX(?,c.CODE)>0 OR CHARINDEX(?,c.{title})>0)"
        params.extend([search,search])
    paging=f" OFFSET {(page-1)*60} ROWS FETCH NEXT 60 ROWS ONLY" if page else ""
    sql=f"""SELECT c.LOGICALREF rid,c.CODE code,c.{title} title,c.ACTIVE inactive,c.{currency} curr,
        a.opening,a.dr,a.cr,a.n,COUNT(*) OVER() matches
        FROM {f}_{card} c WITH (READCOMMITTED)
        LEFT JOIN (SELECT t.{key} account_id,
            SUM(CASE WHEN t.DATE_<? THEN CASE WHEN t.SIGN=0 THEN v.amt ELSE -v.amt END ELSE 0 END) opening,
            SUM(CASE WHEN t.DATE_>=? AND t.SIGN=0 THEN v.amt ELSE 0 END) dr,
            SUM(CASE WHEN t.DATE_>=? AND t.SIGN=1 THEN v.amt ELSE 0 END) cr,
            COUNT(*) n
            FROM {p}_{table} t WITH (READCOMMITTED)
            CROSS APPLY (SELECT CONVERT(decimal(29,6),t.AMOUNT) amt) v
            WHERE t.CANCELLED=0 AND t.DATE_<? GROUP BY t.{key}) a ON a.account_id=c.LOGICALREF
        WHERE {where} ORDER BY c.CODE,c.LOGICALREF{paging} OPTION(MAXDOP 2, RECOMPILE)"""
    rows=fetch(sql,tuple(params))
    headers=["Kasa kodu" if cash else "Banka hesabı","Açıklama","Önceki bakiye (TL)",
             "Borç (TL)","Alacak (TL)","Son bakiye (TL)","Hesap döviz kodu","Durum"]
    data=[]
    for r in rows:
        op,dr,cr=(r[k] or 0 for k in ("opening","dr","cr"))
        code=r["code"] or f"Ref. {r['rid']}"
        values=[code,r["title"],_amount(op),_amount(dr),_amount(cr),_amount(op+dr-cr),r["curr"],
                {0:"Aktif",1:"Pasif"}.get(r["inactive"],"Tanımsız")]
        data.append(dict(kind=kind,ref=r["rid"],no=code,headers=headers,values=values,lines=[],related=[]))
    if not record:
        return dict(rows=data,page=page,total=rows[0]["matches"] if rows else 0) if page else data
    if not data:
        raise ValueError("Hesap bulunamadı.")
    d=data[0]
    d["columns"]=["Tarih","Fiş / hareket","Modül","İşlem kodu","Borç (TL)","Alacak (TL)",
                  "Bakiye (TL)","Açıklama"]
    number="t.FICHENO" if cash else "COALESCE(h.FICHENO,k.FICHENO,s.ROLLNO,t.TRANNO)"
    module="10" if cash else "t.MODULENR"
    joins="" if cash else f"""LEFT JOIN {p}_BNFICHE h ON t.MODULENR=7 AND h.LOGICALREF=t.SOURCEFREF AND h.CANCELLED=0
        LEFT JOIN {p}_KSLINES k ON t.MODULENR=10 AND k.LOGICALREF=t.SOURCEFREF AND k.CANCELLED=0
        LEFT JOIN {p}_CSROLL s ON t.MODULENR=6 AND s.LOGICALREF=t.SOURCEFREF AND s.CANCELLED=0"""
    sql=f"""SELECT m.*,COUNT(*) OVER() matches FROM (
        SELECT t.LOGICALREF rid, t.DATE_ sortdate,CONVERT(varchar(10),t.DATE_,23) dt,
            {number} doc,{module} modnr,t.TRCODE typ,t.SIGN side_,t.AMOUNT amt,t.LINEEXP note,
            SUM(CONVERT(decimal(29,6),CASE WHEN t.SIGN=0 THEN t.AMOUNT ELSE -t.AMOUNT END))
              OVER(ORDER BY t.DATE_,t.LOGICALREF ROWS UNBOUNDED PRECEDING) balance
        FROM {p}_{table} t WITH (READCOMMITTED) {joins}
        WHERE t.{key}=? AND t.CANCELLED=0 AND t.DATE_<?) m
        WHERE m.sortdate>=? ORDER BY m.sortdate,m.rid
        OFFSET {(movement-1)*200} ROWS FETCH NEXT 200 ROWS ONLY OPTION(MAXDOP 2, RECOMPILE)"""
    items=fetch(sql,(record,until,start))
    if movement>1 and not items:
        raise ValueError("Hareketler değişti. Hesabı yeniden açın.")
    d.update(movement=movement,movementCount=items[0]["matches"] if items else 0,targets=[])
    for r in items:
        no=r["doc"] or f"Hareket #{r['rid']}"
        amt=_amount(r["amt"])
        d["lines"].append([r["dt"],no,r["modnr"],r["typ"],0 if r["side_"] else amt,
                           amt if r["side_"] else 0,_amount(r["balance"]),r["note"]])
        d["targets"].append(dict(kind=kind+"fis",ref=r["rid"],no=no))
    return d


def _voucher(fetch,f,p,kind,record):
    # Önce kaynak satırı doğrula. Modülün kendi fiş anahtarı yoksa yalnız o hareketi getir.
    if kind=="kasafis":
        sql=f"""SELECT t.LOGICALREF rid,t.FICHENO doc,10 modnr,t.TRCODE typ,
            CONVERT(varchar(10),t.DATE_,23) dt,k.CODE account_code,
            COALESCE(c.CODE,b.CODE) counterpart,t.SIGN side_,t.AMOUNT amt,t.LINEEXP note,
            b1.LOGICALREF bankline,i.LOGICALREF inv,i.FICHENO invoice_no
            FROM {p}_KSLINES t WITH (READCOMMITTED)
            JOIN {f}_KSCARD k ON k.LOGICALREF=t.CARDREF
            LEFT JOIN {p}_CLFLINE cl ON t.TRCODE IN (11,12) AND cl.LOGICALREF=t.TRANSREF
                AND cl.MODULENR=10 AND cl.SOURCEFREF=t.LOGICALREF AND cl.CANCELLED=0
            LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=cl.CLIENTREF
            LEFT JOIN {p}_BNFLINE b1 ON b1.MODULENR=10 AND b1.SOURCEFREF=t.LOGICALREF
                AND b1.LOGICALREF=t.TRANSREF AND b1.CANCELLED=0
            LEFT JOIN {f}_BANKACC b ON b.LOGICALREF=b1.BNACCREF
            LEFT JOIN {p}_INVOICE i ON t.TRCODE BETWEEN 31 AND 39 AND i.LOGICALREF=t.TRANSREF
                AND i.TRCODE=t.TRCODE-30 AND i.CANCELLED=0
            WHERE t.LOGICALREF=? AND t.CANCELLED=0"""
    elif kind=="bankafis":
        sql=f"""SELECT t.LOGICALREF rid,COALESCE(h.FICHENO,k.FICHENO,s.ROLLNO,t.TRANNO) doc,
            t.MODULENR modnr,t.TRCODE typ,CONVERT(varchar(10),t.DATE_,23) dt,
            b.CODE account_code,COALESCE(c.CODE,cc.CODE) counterpart,t.SIGN side_,t.AMOUNT amt,
            t.LINEEXP note,k.LOGICALREF cashline,h.LOGICALREF headref
            FROM {p}_BNFLINE a WITH (READCOMMITTED)
            LEFT JOIN {p}_BNFICHE h ON a.MODULENR=7 AND a.SOURCEFREF=h.LOGICALREF AND h.CANCELLED=0
            JOIN {p}_BNFLINE t WITH (READCOMMITTED) ON
                ((h.LOGICALREF IS NOT NULL AND t.MODULENR=7 AND t.SOURCEFREF=h.LOGICALREF)
                 OR (h.LOGICALREF IS NULL AND t.LOGICALREF=a.LOGICALREF))
            LEFT JOIN {p}_KSLINES k ON t.MODULENR=10 AND k.LOGICALREF=t.SOURCEFREF AND k.CANCELLED=0
            LEFT JOIN {p}_CSROLL s ON t.MODULENR=6 AND s.LOGICALREF=t.SOURCEFREF AND s.CANCELLED=0
            LEFT JOIN {f}_KSCARD cc ON cc.LOGICALREF=k.CARDREF
            LEFT JOIN {f}_BANKACC b ON b.LOGICALREF=t.BNACCREF
            LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=t.CLIENTREF
            WHERE a.LOGICALREF=? AND a.CANCELLED=0 AND t.CANCELLED=0 ORDER BY t.LINENR,t.LOGICALREF"""
    elif kind=="muhfis":
        sql=f"""SELECT t.LOGICALREF rid,h.FICHENO doc,h.MODULENO modnr,t.TRCODE typ,
            CONVERT(varchar(10),t.DATE_,23) dt,c.CODE account_code,t.CROSSCODE counterpart,
            t.DEBIT dr,t.CREDIT cr,t.LINEEXP note
            FROM {p}_EMFLINE a WITH (READCOMMITTED)
            LEFT JOIN {p}_EMFICHE h ON h.LOGICALREF=a.ACCFICHEREF AND h.CANCELLED=0
            JOIN {p}_EMFLINE t WITH (READCOMMITTED) ON (t.ACCFICHEREF=h.LOGICALREF OR
                (h.LOGICALREF IS NULL AND t.LOGICALREF=a.LOGICALREF))
            LEFT JOIN {f}_EMUHACC c ON c.LOGICALREF=t.ACCOUNTREF
            WHERE a.LOGICALREF=? AND a.CANCELLED=0 AND t.CANCELLED=0 ORDER BY t.LINENO_,t.LOGICALREF"""
    else:
        sql=f"""SELECT t.LOGICALREF rid,COALESCE(h.FICHENO,i.FICHENO,t.TRANNO) doc,
            t.MODULENR modnr,t.TRCODE typ,CONVERT(varchar(10),t.DATE_,23) dt,
            c.CODE account_code,NULL counterpart,t.SIGN side_,t.AMOUNT amt,t.LINEEXP note,
            i.LOGICALREF inv,i.FICHENO invoice_no,k.LOGICALREF cashline
            FROM {p}_CLFLINE a WITH (READCOMMITTED)
            LEFT JOIN {p}_CLFICHE h ON a.MODULENR=5 AND h.LOGICALREF=a.SOURCEFREF AND h.CANCELLED=0
            JOIN {p}_CLFLINE t WITH (READCOMMITTED) ON ((t.MODULENR=5 AND t.SOURCEFREF=h.LOGICALREF)
                OR (h.LOGICALREF IS NULL AND t.LOGICALREF=a.LOGICALREF))
            LEFT JOIN {p}_INVOICE i ON t.MODULENR=4 AND i.LOGICALREF=t.SOURCEFREF AND i.CANCELLED=0
            LEFT JOIN {p}_KSLINES k ON t.MODULENR=10 AND k.LOGICALREF=t.SOURCEFREF AND k.CANCELLED=0
            LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=t.CLIENTREF
            WHERE a.LOGICALREF=? AND a.CANCELLED=0 AND t.CANCELLED=0 ORDER BY t.LINENR,t.LOGICALREF"""
    items=fetch(sql+" OPTION(MAXDOP 2, RECOMPILE)",(record,))
    clicked=next((r for r in items if r["rid"]==record),None)
    if not clicked:
        raise ValueError("Fiş bulunamadı veya hareket iptal edilmiş.")
    no=clicked["doc"] or f"Hareket #{record}"
    lines=[]
    for r in items:
        if "dr" in r:
            dr,cr=r["dr"],r["cr"]
        else:
            dr,cr=(0,r["amt"]) if r["side_"] else (r["amt"],0)
        lines.append([r["rid"],r["account_code"],r["counterpart"],r["typ"],_amount(dr),_amount(cr),r["note"]])
    links=[]
    for k,field in (("kasafis","cashline"),("bankafis","bankline"),("fatura","inv")):
        if clicked.get(field):
            links.append(dict(kind=k,ref=clicked[field],no=clicked.get("invoice_no") or no,date=clicked["dt"]))
    return dict(kind=kind,ref=record,no=no,related=links,lines=lines,voucher=True,
        headers=["Fiş / hareket","Tarih","Modül","Seçili hareket","Borç toplamı (TL)","Alacak toplamı (TL)"],
        values=[no,clicked["dt"],clicked["modnr"],record,round(sum(l[4] for l in lines),2),round(sum(l[5] for l in lines),2)],
        columns=["Hareket","Hesap","Karşı hesap / cari","İşlem kodu","Borç (TL)","Alacak (TL)","Açıklama"])


STOCK = ("stok","lot","lotliste")


def _inventory(fetch,firm,period,kind,first,last,page=1,search="",status="",wh=-1,lot=0,record=0,movement=1):
    f,p=_prefix(firm,period)
    start,end=date.fromisoformat(first),date.fromisoformat(last)
    if start>end or end==date.max or len(search)>120 or status not in ("","Bakiyeli","Negatif","Fiş satırı eksik"):
        raise ValueError("Tarih, arama veya bakiye seçimini kontrol edin.")
    for value,minimum,maximum in ((wh,-1,32767),(lot,0,2147483647),(record,0,2147483647),
                                   (page,0,1000000),(movement,1,1000000)):
        if type(value) is not int or not minimum<=value<=maximum:
            raise ValueError("Ambar, LOT veya sayfa bilgisi geçersiz.")
    if (record and wh<0) or (kind=="lotliste" and not record):
        raise ValueError("Malzeme ve ambar seçin.")
    until=end+timedelta(days=1)
    by_lot=kind!="stok"
    listing=kind=="lotliste"
    if listing:
        page=movement
    item,warehouse=("t.ITEMREF","t.INVENNO") if by_lot else ("t.STOCKREF","t.SOURCEINDEX")
    table=p+("_SLTRANS" if by_lot else "_STLINE")
    lot_key="ISNULL(t.SLREF,0)" if by_lot else "0"
    where=f"t.CANCELLED=0 AND t.LPRODSTAT=0 AND {warehouse}<>-1 AND t.IOCODE IN (1,2,3,4) AND t.DATE_<?"
    args=[until]
    if by_lot:
        qty="t.MAINAMOUNT"
        where+=f" AND {item} IN (SELECT LOGICALREF FROM {f}_ITEMS WHERE TRACKTYPE=1)"
        if record and not listing:
            where+=" AND ISNULL(t.SLREF,0)=?"
            args.append(lot)
    else:
        # Stok ana birim oranında sıfır gelen her katsayı ayrı ayrı 1 kabul edilir.
        qty="t.AMOUNT*COALESCE(NULLIF(t.UINFO2,0),1)*1.0/COALESCE(NULLIF(t.UINFO1,0),1)"
        where+=""" AND t.STATUS=0 AND t.STOCKREF>0 AND t.LINETYPE NOT IN (2,3,4,7,11)
            AND NOT (t.TRCODE IN (5,10) AND t.STFICHEREF=0)"""
    if wh>=0:
        where+=f" AND {warehouse}=?"
        args.append(wh)
    if record:
        where+=f" AND {item}=?"
        args.append(record)
    if search:
        where+=f""" AND ({item} IN (SELECT LOGICALREF FROM {f}_ITEMS WHERE
            CHARINDEX(?,CODE)>0 OR CHARINDEX(?,NAME)>0)"""
        args.extend([search,search])
        if by_lot:
            where+=f" OR t.SLREF IN (SELECT LOGICALREF FROM {p}_SERILOTN WHERE CHARINDEX(?,CODE)>0)"
            args.append(search)
        where+=")"
    lot_group=","+lot_key if by_lot else ""
    exceptions="SUM(CASE WHEN ISNULL(t.STTRANSREF,0)=0 THEN 1 ELSE 0 END)" if by_lot else "0"
    size=200 if listing else 60
    paging=f"OFFSET {(page-1)*size} ROWS FETCH NEXT {size} ROWS ONLY" if page else "OFFSET 0 ROWS FETCH NEXT 50001 ROWS ONLY"
    cutoff={"":"","Bakiyeli":"WHERE ABS(q.closing)>0.000001","Negatif":"WHERE q.closing < -0.000001","Fiş satırı eksik":"WHERE q.orphan_count>0"}[status]
    sql=f"""WITH sums AS (
        SELECT {item} item,{warehouse} wh,{lot_key} sl,{exceptions} orphan_count,
          SUM(CASE WHEN t.DATE_>=? AND t.IOCODE IN (1,2) THEN q.qty ELSE 0 END) incoming,
          SUM(CASE WHEN t.DATE_>=? AND t.IOCODE IN (3,4) THEN q.qty ELSE 0 END) outgoing,
          SUM(CASE WHEN t.IOCODE IN (1,2) THEN q.qty ELSE -q.qty END) closing
        FROM {table} t WITH (READCOMMITTED)
        CROSS APPLY (SELECT CONVERT(float,{qty}) qty) q
        WHERE {where} GROUP BY {item},{warehouse}{lot_group}
    ), selected AS (
        SELECT q.*,COUNT(*) OVER() matches FROM sums q {cutoff}
        ORDER BY q.item,q.wh,q.sl {paging}
    )
    SELECT a.*,i.CODE code,i.NAME title,i.TRACKTYPE track,u.CODE unit,w.NAME whname,n.CODE lot
    FROM selected a
    LEFT JOIN {f}_ITEMS i ON i.LOGICALREF=a.item
    LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=i.UNITSETREF AND u.MAINUNIT=1
    LEFT JOIN L_CAPIWHOUSE w ON w.FIRMNR=? AND w.NR=a.wh
    LEFT JOIN {p}_SERILOTN n ON n.LOGICALREF=a.sl AND n.ITEMREF=a.item
    ORDER BY a.item,a.wh,a.sl OPTION(MAXDOP 2, RECOMPILE)"""
    rows=fetch(sql,tuple([start,start]+args+[firm]))
    if len(rows)>50000:
        raise ValueError("50.000 bakiye satırı aşıldı. Ambar, malzeme veya LOT filtresi kullanın.")
    total=rows[0]["matches"] if rows else 0
    headers=["Malzeme","Açıklama","Ambar"]+(["LOT"] if by_lot else [])+["Ana birim","Önceki","Giriş","Çıkış","Son bakiye"]+(["Fiş satırı eksik"] if by_lot else [])
    data=[]
    for r in rows:
        code=r["code"] or f"Malzeme #{r['item']}"
        whname=str(r["wh"])+" · "+(r["whname"] or "Tanımsız")
        incoming,outgoing,closing=(_amount(r[k]) for k in ("incoming","outgoing","closing"))
        amounts=[round(n,6) for n in (closing-incoming+outgoing,incoming,outgoing,closing)]
        lotcode=r["lot"] or f"Kod yok · Ref {r['sl']}"
        values=[code,r["title"],whname]+([lotcode] if by_lot else [])+[r["unit"],*amounts]+([r["orphan_count"]] if by_lot else [])
        data.append(dict(kind="lot" if by_lot else "stok",ref=r["item"],wh=r["wh"],lot=r["sl"],
                         no=code,headers=headers,values=values,lines=[],related=[],tracked=r["track"]==1))
    if not record:
        return dict(rows=data,page=page,total=total) if page else data
    if not data:
        raise ValueError("Bu seçim için hareket bulunamadı.")
    d=data[0]
    if listing:
        return dict(kind=kind,ref=record,wh=wh,no=d["no"],headers=headers[:3],values=d["values"][:3],
                    columns=["Sıra"]+headers[3:],lines=[[(movement-1)*size+i]+v["values"][3:] for i,v in enumerate(data,1)],
                    targets=[dict(kind="lot",ref=x["ref"],wh=wh,lot=x["lot"],no=x["values"][3]) for x in data],related=[],movement=movement,movementCount=total)
    if kind=="lot" and lot:
        d["trace"]=[dict(kind="iz",ref=lot,no=lotcode)]
    if not by_lot and d["tracked"]:
        d["related"]=[dict(kind="lotliste",ref=record,wh=wh,no=d["no"])]
    stockline="t.STTRANSREF" if by_lot else "t.LOGICALREF"
    typ="t.FICHETYPE" if by_lot else "t.TRCODE"
    sql=f"""WITH ledger AS (
        SELECT t.DATE_ ts,t.LOGICALREF rid,{stockline} lid,t.STFICHEREF sourceid,
            {typ} typ,t.IOCODE io,q.qty,
            SUM(CASE WHEN t.IOCODE IN (1,2) THEN q.qty ELSE -q.qty END)
              OVER(ORDER BY t.DATE_,t.LOGICALREF ROWS UNBOUNDED PRECEDING) balance
        FROM {table} t WITH (READCOMMITTED)
        CROSS APPLY (SELECT CONVERT(float,{qty}) qty) q WHERE {where}
    ), chosen AS (
        SELECT m.*,COUNT(*) OVER() matches FROM ledger m WHERE m.ts>=?
        ORDER BY m.ts,m.rid OFFSET {(movement-1)*200} ROWS FETCH NEXT 200 ROWS ONLY
    )
    SELECT a.*,CONVERT(varchar(10),a.ts,23) dt,h.FICHENO doc,h.TRCODE doc_type,
        h.LOGICALREF hid,b.FICHENO invoice_no,b.LOGICALREF inv
    FROM chosen a
    LEFT JOIN {p}_STLINE l WITH (READCOMMITTED) ON l.LOGICALREF=a.lid AND l.STOCKREF=? AND l.CANCELLED=0
    LEFT JOIN {p}_STFICHE h WITH (READCOMMITTED) ON h.LOGICALREF=l.STFICHEREF AND h.CANCELLED=0
        AND (a.sourceid=h.LOGICALREF OR a.sourceid=0)
    LEFT JOIN {p}_INVOICE b WITH (READCOMMITTED) ON b.LOGICALREF=l.INVOICEREF AND b.CANCELLED=0
    ORDER BY a.ts,a.rid OPTION(MAXDOP 2, RECOMPILE)"""
    entries=fetch(sql,tuple(args+[start,record]))
    if movement>1 and not entries:
        raise ValueError("Hareketler değişti. Malzemeyi yeniden açın.")
    d.update(movement=movement,movementCount=entries[0]["matches"] if entries else 0,targets=[],
             columns=["Tarih","Fiş / hareket","İşlem kodu","Yön","Giriş","Çıkış","Bakiye","Fatura","Hareket ref."])
    for r in entries:
        incoming=r["io"] in (1,2)
        amount=round(_amount(r["qty"]),6)
        no=r["doc"] or r["invoice_no"] or f"Bağlantısız #{r['rid']}"
        d["lines"].append([r["dt"],no,r["typ"],"Giriş" if incoming else "Çıkış",
            amount if incoming else 0,0 if incoming else amount,round(_amount(r["balance"]),6),r["invoice_no"],r["rid"]])
        target=None
        if r["hid"] or r["inv"]:
            k="fatura" if not r["hid"] else ("irsaliye" if r["doc_type"] in (1,2,3,6,7,8) else "fis")
            if r["hid"] and r["doc_type"] in PROD_CODES:
                k=PROD_CODES[r["doc_type"]]
            target=dict(kind=k,ref=r["hid"] or r["inv"],no=no,line=r["lid"])
            if k in PROD_CODES.values():
                if by_lot:
                    target["line"]=r["rid"]
                else:
                    target["stockLine"]=r["lid"]
        d["targets"].append(target)
    return d


# Standart emir firma kartıdır. Hızlı üretim ve fişler dönem tablolarındadır.
PROD_CODES = {11: "fire", 12: "sarf", 13: "giris"}
PROD_LABELS = {11: "Fire", 12: "Sarf", 13: "Üretimden giriş"}
PRODUCTION = ("uretim", "hizli", *PROD_CODES.values())


def _production(fetch, firm, period, kind, first, last, page=0, search="", wh=-1, record=0, movement=1):
    f,p = _prefix(firm,period)
    start,end = date.fromisoformat(first),date.fromisoformat(last)
    if start>end or end==date.max or len(search)>120:
        raise ValueError("Geçerli bir tarih aralığı ve arama değeri girin.")
    for value,minimum,maximum in ((wh,-1,32767),(page,0,1000000),(movement,1,1000000)):
        if type(value) is not int or not minimum<=value<=maximum:
            raise ValueError("Ambar veya sayfa geçersiz.")
    order = kind in ("uretim","hizli")
    quick = kind=="hizli"
    # Bir fiş satırı birden fazla LOT'a bölünebilir. LOT varsa yalnız dağıtılan miktarı oku.
    joins = f"""JOIN {p}_STLINE l ON l.STFICHEREF=a.LOGICALREF AND l.CANCELLED=0
        AND l.LPRODSTAT=0 AND l.STATUS=0 AND l.LINETYPE NOT IN (2,3,4,7,11) AND l.STOCKREF>0
        LEFT JOIN {p}_SLTRANS s ON s.STTRANSREF=l.LOGICALREF AND s.ITEMREF=l.STOCKREF
          AND s.CANCELLED=0 AND s.LPRODSTAT=0 AND (s.STFICHEREF=a.LOGICALREF OR ISNULL(s.STFICHEREF,0)=0)
        LEFT JOIN {f}_ITEMS m ON m.LOGICALREF=l.STOCKREF
        LEFT JOIN {p}_SERILOTN n ON n.LOGICALREF=s.SLREF AND n.ITEMREF=s.ITEMREF"""
    actual = "a.CANCELLED=0 AND a.PRODSTAT=0 AND a.TRCODE IN (11,12,13)"
    if order:
        table = p+"_QPRODUCT" if quick else f+"_PRODORD"
        source = f"""{table} h LEFT JOIN {f}_ITEMS i ON i.LOGICALREF=h.ITEMREF
            LEFT JOIN {f}_UNITSETL u ON u.LOGICALREF=h.UOMREF"""
        qty = "NULL planned,h.AMOUNT produced" if quick else "h.PLNAMOUNT planned,h.ACTAMOUNT produced"
        cols = f"i.CODE code,i.NAME title,u.CODE unit,{qty},h.STATUS state"
        where = "1=1" if quick else "h.CANCELLED=0"
        key = "QPRODFCREF" if quick else "PRODORDERREF"
        head_search = "CHARINDEX(?,i.CODE)>0 OR CHARINDEX(?,i.NAME)>0"
        labels = ["Emir no","Tarih","Mamul","Açıklama"]+([] if quick else ["Planlanan"])+["Gerçekleşen","Birim","Durum kodu"]
    else:
        code = next(k for k,v in PROD_CODES.items() if v==kind)
        source = f"""{p}_STFICHE h LEFT JOIN {f}_PRODORD o ON o.LOGICALREF=h.PRODORDERREF AND o.CANCELLED=0
            LEFT JOIN {p}_QPRODUCT q ON q.LOGICALREF=h.QPRODFCREF"""
        cols = """h.SOURCEINDEX wh,o.LOGICALREF oid,o.FICHENO ono,CONVERT(varchar(10),o.DATE_,23) odt,
            q.LOGICALREF qid,q.FICHENO qno,CONVERT(varchar(10),q.DATE_,23) qdt"""
        where = f"h.CANCELLED=0 AND h.PRODSTAT=0 AND h.TRCODE={code}"
        key = "LOGICALREF"
        head_search = "CHARINDEX(?,o.FICHENO)>0 OR CHARINDEX(?,q.FICHENO)>0"
        labels = ["Fiş no","Tarih","Fiş ambarı","Üretim emri","Hızlı üretim","Bağlantı"]
    if record:
        where += " AND h.LOGICALREF=?"
        args = [record]
    else:
        where += " AND h.DATE_>=? AND h.DATE_<?"
        args = [start,end+timedelta(days=1)]
        if search or wh>=0:
            match = f"""SELECT 1 FROM {p}_STFICHE a {joins}
                WHERE a.{key}=h.LOGICALREF AND {actual}"""
            if wh>=0:
                match += " AND COALESCE(s.INVENNO,l.SOURCEINDEX)=?"
            if search:
                line_search = """CHARINDEX(?,a.FICHENO)>0 OR CHARINDEX(?,m.CODE)>0
                    OR CHARINDEX(?,m.NAME)>0 OR CHARINDEX(?,n.CODE)>0"""
                header = f"CHARINDEX(?,h.FICHENO)>0 OR {head_search}"
                if wh<0:
                    where += f" AND ({header} OR EXISTS ({match} AND ({line_search})))"
                    args += [search]*7
                else:
                    where += f" AND EXISTS ({match} AND ({header} OR {line_search}))"
                    args += [wh]+[search]*7
            else:
                where += f" AND EXISTS ({match})"
                args.append(wh)
    offset,limit = ((page-1)*60,60) if page else (0,50001)
    rows = fetch(f"""SELECT h.LOGICALREF rid,h.FICHENO num,CONVERT(varchar(10),h.DATE_,23) dt,
        {cols},COUNT(*) OVER() matches FROM {source} WHERE {where}
        ORDER BY h.DATE_ DESC,h.LOGICALREF DESC OFFSET {offset} ROWS FETCH NEXT {limit} ROWS ONLY
        OPTION(MAXDOP 2, RECOMPILE)""",tuple(args))
    if len(rows)>50000:
        raise ValueError("Excel için en fazla 50.000 kayıt seçin.")
    docs = []
    for r in rows:
        values = [r["num"],r["dt"]]
        related = []
        if order:
            values.extend([r["code"],r["title"]])
            if not quick:
                values.append(_amount(r["planned"]))
            values.extend([_amount(r["produced"]),r["unit"],r["state"]])
        else:
            for parent,prefix in (("uretim","o"),("hizli","q")):
                if r[prefix+"id"]:
                    related.append(dict(kind=parent,ref=r[prefix+"id"],no=r[prefix+"no"],date=r[prefix+"dt"]))
            values.extend([r["wh"],r["ono"],r["qno"],"Bağlı" if related else "Emir bağlantısı yok"])
        docs.append(dict(kind=kind,ref=r["rid"],no=r["num"],date=r["dt"],headers=labels,
                         values=values,related=related,lines=[]))
    if not record:
        return dict(rows=docs,total=rows[0]["matches"] if rows else 0,page=page) if page else docs
    if not docs:
        raise ValueError("Üretim kaydı bulunamadı veya iptal edilmiş.")
    d = docs[0]
    lines = fetch(f"""SELECT a.LOGICALREF fid,a.FICHENO num,a.TRCODE typ,CONVERT(varchar(10),a.DATE_,23) dt,
        l.LOGICALREF lid,l.STOCKREF item,m.CODE code,m.NAME title,m.TRACKTYPE track,
        COALESCE(s.INVENNO,l.SOURCEINDEX) wh,n.CODE lot,s.SLREF sl,s.LOGICALREF sid,u.CODE unit,
        CASE WHEN s.LOGICALREF IS NOT NULL THEN s.MAINAMOUNT
          ELSE l.AMOUNT*COALESCE(NULLIF(l.UINFO2,0),1)*1.0/COALESCE(NULLIF(l.UINFO1,0),1) END qty,
        COUNT(*) OVER() matches FROM {p}_STFICHE a {joins}
        LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=m.UNITSETREF AND u.MAINUNIT=1
        WHERE {actual} AND a.{key}=?
        ORDER BY a.DATE_,a.LOGICALREF,l.LOGICALREF,s.LOGICALREF
        OFFSET {(movement-1)*200} ROWS FETCH NEXT 200 ROWS ONLY OPTION(MAXDOP 2, RECOMPILE)""",(record,))
    d.update(columns=["Tür","Fiş no","Tarih","Ambar","Malzeme","Açıklama","LOT / seri","Miktar","Ana birim","Satır ref."],
             movement=movement,movementCount=lines[0]["matches"] if lines else 0,
             targets=[],targetCol=1 if order else 6,ids=[])
    trace={}
    for r in lines:
        if r["track"]==1 and r["lot"] and r["sl"]:
            trace[r["sl"]]=dict(kind="iz",ref=r["sl"],no=(r["code"] or "")+" · "+(r["lot"] or ""))
        label = r["lot"] or ("Takipsiz" if r["track"]==0 and not r["sid"] else "LOT / seri eksik")
        d["lines"].append([PROD_LABELS[r["typ"]],r["num"],r["dt"],r["wh"],r["code"],r["title"],
                           label,round(_amount(r["qty"]),6),r["unit"],r["lid"]])
        line_id = r["sid"] or -r["lid"]
        d["ids"].append(line_id)
        target = None
        if order:
            target = dict(kind=PROD_CODES[r["typ"]],ref=r["fid"],no=r["num"],line=line_id)
        elif r["track"]==1 and r["lot"] and r["sl"] and r["wh"] is not None and r["wh"]>=0:
            target = dict(kind="lot",ref=r["item"],no=r["lot"],wh=r["wh"],lot=r["sl"])
        d["targets"].append(target)
    d["trace"]=list(trace.values())
    return d


# İzleme anahtarı seçili dönemin SERILOTN referansıdır. Metin benzerliği bağ kurmaz.
def _trace_list(fetch,firm,period,first,last,page,search,field,wh,opening=False):
    f,p=_prefix(firm,period)
    start,end=date.fromisoformat(first),date.fromisoformat(last)
    if (start>end or end==date.max or type(page) is not int or not 0<=page<=1000000
            or type(wh) is not int or not -1<=wh<=32767 or len(search)>120
            or field not in ("no","item","invoice","customer")):
        raise ValueError("Tarih, arama, ambar veya sayfa geçersiz.")
    if opening and field not in ("no","item"):
        raise ValueError("Malzeme veya LOT seçin.")
    sales=not opening and (field in ("invoice","customer") or not search)
    where="b.DATE_>=? AND b.DATE_<? AND b.TRCODE IN (7,8) AND a.TRCODE IN (7,8) AND s.IOCODE=4" if sales else "s.DATE_>=? AND s.DATE_<?"
    args=[start,end+timedelta(days=1)]
    if wh>=0:
        where+=" AND s.INVENNO=?"
        args.append(wh)
    if search:
        fields={"no":["n.CODE"],"item":["m.CODE","m.NAME"],"invoice":["b.FICHENO"],
                "customer":["c.CODE","c.DEFINITION_"]}[field]
        where+=" AND ("+" OR ".join(f"CHARINDEX(?,{col})>0" for col in fields)+")"
        args.extend([search]*len(fields))
    offset,size=((page-1)*60,60) if page else (0,50001)
    source=f"""{p}_SERILOTN n JOIN {p}_SLTRANS s WITH (READCOMMITTED)
        ON n.LOGICALREF=s.SLREF AND n.ITEMREF=s.ITEMREF
        JOIN {p}_STLINE l ON l.LOGICALREF=s.STTRANSREF AND l.STOCKREF=s.ITEMREF
        JOIN {p}_STFICHE a ON a.LOGICALREF=l.STFICHEREF"""
    if sales:
        # Boş arama yalnız son faturaların LOT'larını getirir.
        top="" if search else "TOP (30)"
        order="" if search else "ORDER BY b.DATE_ DESC,b.LOGICALREF DESC"
        where=where.replace(" AND a.TRCODE IN (7,8) AND s.IOCODE=4","")
        if wh>=0:
            where=where.replace(" AND s.INVENNO=?","")
            args.append(args.pop(2))
        source=f"""(SELECT {top} b.LOGICALREF,b.DATE_,b.FICHENO,c.CODE,c.DEFINITION_
            FROM {p}_INVOICE b LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=b.CLIENTREF
            WHERE {where} AND b.CANCELLED=0 {order}) b
            JOIN {p}_STFICHE a ON b.LOGICALREF=a.INVOICEREF
            JOIN {p}_STLINE l ON l.STFICHEREF=a.LOGICALREF AND (ISNULL(l.INVOICEREF,0)=0 OR l.INVOICEREF=b.LOGICALREF)
            JOIN {p}_SLTRANS s WITH (READCOMMITTED) ON s.STTRANSREF=l.LOGICALREF AND s.ITEMREF=l.STOCKREF
            JOIN {p}_SERILOTN n ON n.LOGICALREF=s.SLREF AND n.ITEMREF=s.ITEMREF"""
        where="a.TRCODE IN (7,8) AND s.IOCODE=4"+(" AND s.INVENNO=?" if wh>=0 else "")
    if opening:
        where+=" AND a.TRCODE=14 AND s.IOCODE IN (1,2)"
    group=",b.LOGICALREF,b.FICHENO,b.DATE_,b.CODE,b.DEFINITION_" if sales else ""
    extra=",b.FICHENO bill,b.CODE customer,b.DEFINITION_ customername" if sales else ""
    if opening:
        group=",a.LOGICALREF,a.FICHENO,u.CODE"
        extra=",a.FICHENO doc,SUM(s.MAINAMOUNT) qty,u.CODE unit"
    unit_join=f"LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=m.UNITSETREF AND u.MAINUNIT=1" if opening else ""
    dt="b.DATE_" if sales else "MAX(s.DATE_)"
    rows=fetch(f"""SELECT s.SLREF sl,n.CODE lot,m.CODE code,m.NAME title,s.INVENNO wh,
        CONVERT(varchar(10),{dt},23) dt,COUNT(*) OVER() matches {extra}
        FROM {source}
        JOIN {f}_ITEMS m ON m.LOGICALREF=s.ITEMREF AND m.TRACKTYPE=1
        {unit_join}
        WHERE {where} AND (s.STFICHEREF=a.LOGICALREF OR ISNULL(s.STFICHEREF,0)=0) AND s.CANCELLED=0 AND s.LPRODSTAT=0 AND l.CANCELLED=0 AND l.LPRODSTAT=0
          AND l.STATUS=0 AND l.LINETYPE NOT IN (2,3,4,7,11) AND a.CANCELLED=0 AND a.PRODSTAT=0
        GROUP BY s.SLREF,n.CODE,m.CODE,m.NAME,s.INVENNO {group}
        ORDER BY {dt} DESC,s.SLREF DESC,s.INVENNO {',b.LOGICALREF' if sales else ',a.LOGICALREF' if opening else ''}
        OFFSET {offset} ROWS FETCH NEXT {size} ROWS ONLY
        OPTION({"" if opening else "FORCE ORDER, LOOP JOIN," if not search else "FORCE ORDER," if sales or field=="no" else ""} MAXDOP 2, RECOMPILE)""",tuple(args))
    if len(rows)>50000:
        raise ValueError("Excel için en fazla 50.000 kayıt seçin.")
    labels=["LOT","Malzeme","Açıklama","Ambar"]+(["Fatura tarihi","Fatura","Cari kodu","Müşteri"] if sales else ["Son hareket"])
    if opening:
        labels=labels[:4]+["Devir tarihi","Devir fişi","Açılış","Birim"]
    data=[]
    for r in rows:
        values=[r["lot"],r["code"],r["title"],r["wh"],r["dt"]]
        if sales:
            values.extend([r["bill"],r["customer"],r["customername"]])
        if opening:
            values.extend([r["doc"],round(_amount(r["qty"]),6),r["unit"]])
        data.append(dict(kind="devirlot" if opening else "iz",ref=r["sl"],no=r["lot"],headers=labels,values=values,lines=[]))
    return dict(rows=data,total=rows[0]["matches"] if rows else 0,page=page) if page else data


def _trace_read(fetch,f,p,source,refs):
    # Referansları gruplu oku. Emir satırlarında LOT dağıtımı eksikse satırı koru.
    keys={"lot":"s.SLREF","uretim":"a.PRODORDERREF","hizli":"a.QPRODFCREF"}
    orders=source!="lot"
    if not refs:
        return []
    marks=",".join("?" for _ in refs)
    cond="a.TRCODE IN (11,12,13)" if orders else "m.TRACKTYPE=1 AND n.LOGICALREF IS NOT NULL"
    return fetch(f"""SELECT TOP (12001) a.LOGICALREF fid,a.FICHENO doc,a.TRCODE typ,
        CONVERT(varchar(10),a.DATE_,23) dt,l.LOGICALREF lid,l.STOCKREF item,m.CODE code,m.NAME title,
        COALESCE(s.INVENNO,l.SOURCEINDEX) wh,n.CODE lot,n.LOGICALREF sl,s.LOGICALREF sid,
        s.INSLTRANSREF origin,s.IOCODE io,u.CODE unit,m.TRACKTYPE track,
        CASE WHEN s.LOGICALREF IS NOT NULL THEN s.MAINAMOUNT ELSE
          l.AMOUNT*COALESCE(NULLIF(l.UINFO2,0),1)*1.0/COALESCE(NULLIF(l.UINFO1,0),1) END qty,
        o.LOGICALREF oid,o.FICHENO ono,q.LOGICALREF qid,q.FICHENO qno,
        b.LOGICALREF bid,b.FICHENO bill,b.TRCODE bt,CONVERT(varchar(10),b.DATE_,23) bdt,
        c.CODE customer,c.DEFINITION_ customername,
        COALESCE(NULLIF(l.INVOICEREF,0),a.INVOICEREF) billref
        FROM {p}_STFICHE a WITH (READCOMMITTED)
        JOIN {p}_STLINE l ON l.STFICHEREF=a.LOGICALREF AND l.CANCELLED=0 AND l.LPRODSTAT=0
          AND l.STATUS=0 AND l.LINETYPE NOT IN (2,3,4,7,11)
        JOIN {f}_ITEMS m ON m.LOGICALREF=l.STOCKREF
        LEFT JOIN {p}_SLTRANS s WITH (READCOMMITTED) ON s.STTRANSREF=l.LOGICALREF AND s.ITEMREF=l.STOCKREF
          AND s.CANCELLED=0 AND s.LPRODSTAT=0 AND (s.STFICHEREF=a.LOGICALREF OR ISNULL(s.STFICHEREF,0)=0)
        LEFT JOIN {p}_SERILOTN n ON n.LOGICALREF=s.SLREF AND n.ITEMREF=s.ITEMREF
        LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=m.UNITSETREF AND u.MAINUNIT=1
        LEFT JOIN {f}_PRODORD o ON o.LOGICALREF=a.PRODORDERREF AND o.CANCELLED=0
        LEFT JOIN {p}_QPRODUCT q ON q.LOGICALREF=a.QPRODFCREF
        LEFT JOIN {p}_INVOICE b ON b.LOGICALREF=COALESCE(NULLIF(l.INVOICEREF,0),a.INVOICEREF)
          AND b.CANCELLED=0 AND (ISNULL(a.INVOICEREF,0)=0 OR a.INVOICEREF=b.LOGICALREF)
          AND ((a.TRCODE IN (7,8) AND b.TRCODE IN (7,8)) OR (a.TRCODE IN (2,3) AND b.TRCODE IN (2,3)))
        LEFT JOIN {f}_CLCARD c ON c.LOGICALREF=COALESCE(b.CLIENTREF,a.CLIENTREF)
        WHERE {keys[source]} IN ({marks}) AND {cond} AND a.CANCELLED=0 AND a.PRODSTAT=0
        OPTION(MAXDOP 2, RECOMPILE)""",tuple(refs))



def _trace_order(r):
    if bool(r["oid"])==bool(r["qid"]):
        return None
    return ("uretim",r["oid"]) if r["oid"] else ("hizli",r["qid"])


def _trace_origin(row,index):
    """Çıkışın kaynak girişine ambar transferlerinin iki ayağı üzerinden git."""
    seen=set()
    current=row
    while current.get("origin") and current["origin"] not in seen:
        seen.add(current["origin"])
        src=index.get(current["origin"])
        if not src or src["sl"]!=row["sl"] or src["item"]!=row["item"]:
            return None
        if src["typ"]!=25:
            return src if src["io"] in (1,2) else None
        current=src
    return None


def _trace(fetch,firm,period,ref):
    f,p=_prefix(firm,period)
    def read(key,ids):
        ids=sorted(ids)
        result=[]
        for start in range(0,len(ids),500):
            result.extend(_trace_read(fetch,f,p,key,ids[start:start+500]))
            if len(result)>12000:
                raise ValueError("Bu bağlantı 12.000 hareketi aşıyor. İlgili mamul LOT’unu veya üretim emrini doğrudan açın.")
        return result
    root=read("lot",{ref})
    if not root:
        raise ValueError("Bu dönemde geçerli LOT hareketi bulunamadı.")
    backward={_trace_order(r) for r in root if r["typ"]==13 and r["io"]==1}
    forward={_trace_order(r) for r in root if r["typ"]==12 and r["io"]==4}
    orders=(backward|forward)-{None}
    work=[]
    for k in ("uretim","hizli"):
        work.extend(read(k,{v for t,v in orders if t==k}))
    # Geri bakışta aynı emrin diğer mamullerini seçili mamul gibi göstermeyin.
    products={r["sid"]:r for r in work if r["typ"]==13 and r["io"]==1 and r["sl"] and _trace_order(r)
              and r["track"]==1 and _trace_order(r) in forward}
    other={r["sl"] for r in products.values()}-{ref}
    events=root+read("lot",other)
    index={r["sid"]:r for r in events}
    parts={}
    def add(r,stage,description,owner=None):
        key=r["sid"] or -r["lid"]
        if key in parts:
            return
        owner=owner or r
        order=_trace_order(owner) if owner["typ"] in PROD_CODES else None
        order_no=(owner["ono"] or owner["qno"]) if order else None
        invoice=stage in ("Satış","İade","Olası satış") and r["bid"]
        client=stage in ("Satış","İade","Sevk","İade irsaliyesi","Kontrol","Olası satış","Olası sevk")
        label=r["lot"] or ("Takipsiz" if r["track"]==0 else "LOT eksik")
        line=[stage,label,r["code"],round(_amount(r["qty"]),6),r["unit"],order_no,
              r["bill"] if invoice else None,r["customername"] if client else None,
              r["customer"] if client else None,r["bdt"] if invoice else None,r["doc"],r["dt"],
              r["wh"],r["title"],r["sid"],description]
        links={}
        if r["sl"] and r["sl"]!=ref and r["track"]==1:
            links[1]=dict(kind="iz",ref=r["sl"],no=label)
        if order:
            links[5]=dict(kind=order[0],ref=order[1],no=order_no)
        if invoice:
            links[6]=dict(kind="fatura",ref=r["bid"],no=r["bill"],line=r["lid"])
        kind=PROD_CODES.get(r["typ"],"irsaliye" if r["typ"] in (1,2,3,6,7,8) else "fis")
        links[10]=dict(kind=kind,ref=r["fid"],no=r["doc"],line=key if kind in PROD_CODES.values() else r["lid"])
        parts[key]=(line,links)

    for r in root:
        typ=r["typ"]
        if typ in PROD_CODES:
            add(r,{11:"Fire",12:"Sarf",13:"Mamul"}[typ],
                "Seçili LOT" if _trace_order(r) else "Emir bağlantısı doğrulanamadı")
        elif typ not in (2,3,7,8):
            stage={1:"Alış",14:"Devir",25:"Transfer"}.get(typ,"Stok")
            add(r,stage,"Seçili LOT · "+("Giriş" if r["io"] in (1,2) else "Çıkış"))
    for r in work:
        k=_trace_order(r)
        if r["typ"] in (11,12) and k in backward and k:
            add(r,"Sarf" if r["typ"]==12 else "Fire","Aynı emir · "+("tüketim" if r["typ"]==12 else "fire"))
        elif r["typ"]==13 and k in forward and k:
            add(r,"Mamul","Aynı emir · üretimden giriş")
    for r in events:
        typ=r["typ"]
        if typ not in (2,3,7,8,12):
            continue
        if typ==12 and r["sl"]==ref:
            continue
        src=_trace_origin(r,index)
        if r["sl"]!=ref and src and src["sid"] not in products:
            continue
        linked=src and src["typ"]==13
        basis=("Giriş fişi "+str(src["doc"]) if linked else
               "Başka giriş · "+str(src["doc"]) if src else "Yalnız LOT ortak · giriş doğrulanamadı")
        if typ==12:
            add(r,"Sonraki sarf",basis)
            continue
        sale=typ in (7,8)
        if (sale and r["io"]!=4) or (not sale and r["io"]!=1):
            continue
        if r["bid"]:
            stage="Satış" if sale else "İade"
        elif r["billref"]:
            stage="Kontrol"
            basis="Fatura bağlantısı geçersiz veya iptal"
        else:
            stage="Sevk" if sale else "İade irsaliyesi"
            basis="Faturasız · "+basis
        if sale and r["sl"]!=ref and not linked and stage!="Kontrol":
            stage="Olası satış" if r["bid"] else "Olası sevk"
        add(r,stage,basis if sale else "Aynı LOT · iade ayrı gösterilir",src if linked else None)
    seed=root[0]
    priority=["Satış","Sevk","Kontrol","Olası satış","Olası sevk","İade","İade irsaliyesi","Mamul","Sarf","Fire","Sonraki sarf"]
    rows=sorted(parts.values(),key=lambda pair:(
        priority.index(pair[0][0]) if pair[0][0] in priority else 99,pair[0][11],pair[0][14] or 0))
    bills={links[6]["ref"] for line,links in rows if line[0]=="Satış"}
    return dict(kind="iz",ref=ref,no=seed["lot"],headers=["LOT","Malzeme","Açıklama","Bağlı emir","Satış faturası"],
                values=[seed["lot"],seed["code"],seed["title"],len(orders),len(bills)],
                columns=["Hareket","LOT","Malzeme","Miktar","Birim","Emir","Fatura","Müşteri","Cari kodu",
                         "Fatura tarihi","Fiş","Fiş tarihi","Ambar","Açıklama","LOT hareket ref.","Bağlantı"],
                lines=[r[0] for r in rows],traceLinks=[r[1] for r in rows],related=[])



# Farklı tablolardaki aynı LOGICALREF aynı LOT anlamına gelmez.
def _bridge_rows(fetch,scope,*,ref=None,code=None,lot=None,alternate=None):
    f,p=_prefix(*scope)
    args=[]
    if ref is not None:
        where="n.LOGICALREF=?"
        args.append(ref)
    else:
        where="m.CODE=? AND n.CODE"+("<>?" if alternate else "=?")
        args.extend([code,lot])
    opened="a.TRCODE=14 AND s.IOCODE IN (1,2)"
    outgoing="a.TRCODE IN (7,8) AND s.IOCODE=4"
    incoming="a.TRCODE=1 AND s.IOCODE=1"
    balance="SUM(CASE WHEN s.IOCODE IN (1,2) THEN s.MAINAMOUNT ELSE -s.MAINAMOUNT END)"
    having=""
    if alternate=="old":
        having=f"HAVING {balance}>0.000001"
    elif alternate=="new":
        having=f"HAVING MAX(CASE WHEN {opened} THEN 1 ELSE 0 END)=1"
    return fetch(f"""SELECT TOP (501) n.LOGICALREF sl,n.CODE lot,m.CODE code,m.NAME title,
        s.INVENNO wh,u.CODE unit,ISNULL(n.VARIANTREF,0) variant,
        {balance} closing,SUM(CASE WHEN {opened} THEN s.MAINAMOUNT ELSE 0 END) opening,
        COUNT(DISTINCT CASE WHEN {opened} THEN a.LOGICALREF END) opens,
        MIN(CASE WHEN {opened} THEN a.LOGICALREF END) fid,MIN(CASE WHEN {opened} THEN a.FICHENO END) doc,
        SUM(CASE WHEN {incoming} THEN s.MAINAMOUNT ELSE 0 END) received,
        SUM(CASE WHEN {outgoing} THEN s.MAINAMOUNT ELSE 0 END) shipped,
        CONVERT(varchar(10),MIN(CASE WHEN {incoming} THEN a.DATE_ END),23) in_first,
        CONVERT(varchar(10),MAX(CASE WHEN {incoming} THEN a.DATE_ END),23) in_last,
        CONVERT(varchar(10),MIN(CASE WHEN {outgoing} THEN a.DATE_ END),23) out_first,
        CONVERT(varchar(10),MAX(CASE WHEN {outgoing} THEN a.DATE_ END),23) out_last,
        COUNT(DISTINCT b.LOGICALREF) bills,MIN(b.LOGICALREF) bid,MIN(b.FICHENO) bill
        FROM {p}_SERILOTN n WITH (READCOMMITTED)
        JOIN {f}_ITEMS m ON m.LOGICALREF=n.ITEMREF AND m.TRACKTYPE=1
        JOIN {p}_SLTRANS s WITH (READCOMMITTED) ON s.SLREF=n.LOGICALREF AND s.ITEMREF=n.ITEMREF
        JOIN {p}_STLINE l ON l.LOGICALREF=s.STTRANSREF AND l.STOCKREF=s.ITEMREF
        JOIN {p}_STFICHE a ON a.LOGICALREF=l.STFICHEREF AND (s.STFICHEREF=a.LOGICALREF OR ISNULL(s.STFICHEREF,0)=0)
        LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=m.UNITSETREF AND u.MAINUNIT=1
        LEFT JOIN {p}_INVOICE b ON b.LOGICALREF=COALESCE(NULLIF(l.INVOICEREF,0),a.INVOICEREF)
          AND {outgoing} AND b.TRCODE IN (7,8) AND b.CANCELLED=0
          AND (ISNULL(a.INVOICEREF,0)=0 OR a.INVOICEREF=b.LOGICALREF)
        WHERE {where} AND s.CANCELLED=0 AND s.LPRODSTAT=0 AND s.IOCODE IN (1,2,3,4) AND s.INVENNO>=0
          AND l.CANCELLED=0 AND l.LPRODSTAT=0 AND l.STATUS=0 AND l.LINETYPE NOT IN (2,3,4,7,11)
          AND a.CANCELLED=0 AND a.PRODSTAT=0
        GROUP BY n.LOGICALREF,n.CODE,m.CODE,m.NAME,s.INVENNO,u.CODE,n.VARIANTREF
        {having} ORDER BY n.LOGICALREF,s.INVENNO OPTION(MAXDOP 2, RECOMPILE)""",tuple(args))


def _bridge_classify(row,roots,side,continuation):
    """Her evrak kendi döneminde kalır. İki dönemin miktarları birleştirilmez."""
    if side=="root":
        return "Başlangıç",None,"Seçilen LOT · dönem içindeki tüm ambarlar"
    if not row["unit"] or row["unit"]!=roots[0]["unit"] or row["variant"] or roots[0]["variant"]:
        return "Kontrol",None,"Birim veya varyant doğrulanamadı"
    same=[r for r in roots if r["wh"]==row["wh"]]
    exact=row["lot"]==roots[0]["lot"] and row["code"]==roots[0]["code"]
    if side in ("old","new") and same:
        old,new=(row,same[0]) if side=="old" else (same[0],row)
        if new["opens"]:
            if not exact:
                return "Devir adayı",None,"LOT değişmiş · aynı malzeme ve ambar, dağılım bilinmiyor"
            if not continuation:
                return "Devir adayı",None,"Firma devamlılığı doğrulanamadı"
            delta=round(_amount(new["opening"])-_amount(old["closing"]),6)
            if delta:
                return "Devir farkı",delta,"Yeni açılış − önceki kapanış"
            if _amount(new["opening"])>0:
                return "Devir uyumlu",delta,"Ardışık dönem · malzeme, LOT, ambar, birim ve miktar aynı"
    if exact and side=="overlap":
        for r in roots:
            for a,b,label in [(r,row,"Giden sevk"),(row,r,"Gelen alış")]:
                if (a["out_first"] and a["out_first"]==a["out_last"]==b["in_first"]==b["in_last"]
                        and a["shipped"] and abs(a["shipped"]-b["received"])<0.000001):
                    return "Transfer adayı",None,label+" · tarih ve miktar aynı, belgeleri karşılaştırın"
    return "LOT adayı",None,"Malzeme ve LOT kodu ortak · belge bağı kanıtlanmadı"


def _bridge(fetch,firm,period,ref,periods):
    home=(firm,period)
    scopes={}
    for r in periods:
        key=(r["firm"],r["period"])
        _prefix(*key)
        if r.get("beg") and r.get("finish"):
            scopes[key]=(date.fromisoformat(r["beg"]),date.fromisoformat(r["finish"]))
    if home not in scopes:
        raise ValueError("Başlangıç firması veya dönemi kullanımda değil.")
    roots=_bridge_rows(fetch,home,ref=ref)
    if not roots:
        raise ValueError("Bu dönem için fişe bağlı LOT hareketi yok.")
    seed=roots[0]
    if not (seed["code"] or "").strip() or not (seed["lot"] or "").strip():
        raise ValueError("Karşılaştırma için malzeme ve LOT kodu gereklidir.")
    # Vergi numarası uygulamaya taşınmaz. Sadece devamlılığı destekleyen firma kontrolü yapılır.
    family={firm}
    warnings=[]
    try:
        family.update(r["nr"] for r in fetch("""SELECT f.NR nr FROM L_CAPIFIRM f
            JOIN L_CAPIFIRM a ON a.NR=? AND a.TAXNR=f.TAXNR
            WHERE LEN(RTRIM(a.TAXNR))>=10 AND a.TAXNR NOT LIKE '%[^0-9]%'
              AND a.TAXNR<>REPLICATE(LEFT(a.TAXNR,1),LEN(a.TAXNR))""",(firm,)))
    except Exception:
        warnings.append("Firma devamlılığı için vergi numarası kontrol edilemedi.")
    beg,finish=scopes[home]
    records=[]
    totals=[]
    def collect(key,rows,side,continuation):
        if len(rows)>500:
            warnings.append(f"{key[0]}/{key[1]} · ilk 500 ambar ve LOT satırı gösteriliyor")
        for r in rows[:500]:
            status,delta,note=_bridge_classify(r,roots,side,continuation)
            if r["lot"]!=seed["lot"] and status!="Devir adayı":
                continue
            records.append((key,r,status,delta,note))
    collect(home,roots,"root",True)
    for key,(a,b) in sorted(scopes.items(),key=lambda x:x[1]):
        if key==home:
            continue
        side=("old" if (beg-b).days==1 else "new" if (a-finish).days==1 else
              "overlap" if a<=finish and b>=beg else "other")
        continuation=key[0] in family or any((x["firm"],x["period"])==key
            and (x.get("paired") or home in x.get("peers",())) for x in periods)
        try:
            rows=_bridge_rows(fetch,key,code=seed["code"],lot=seed["lot"])
            collect(key,rows,side,continuation)
            # Toplu açılışlarda eski LOT kodu kaybolabilir. Satırları aday olarak tut.
            if continuation and side in ("old","new"):
                missing={r["wh"] for r in roots if (r["opens"] if side=="old" else r["closing"]>0)
                         and not any(t["wh"]==r["wh"] and (t["closing"]>0 if side=="old" else t["opens"]) for t in rows)}
                if missing:
                    extra=_bridge_rows(fetch,key,code=seed["code"],lot=seed["lot"],alternate=side)
                    if len(extra)>500:
                        warnings.append(f"{key[0]}/{key[1]} · alternatif LOT taraması 500 satırla sınırlı")
                    collect(key,[r for r in extra[:500] if r["wh"] in missing],side,continuation)
                    old,new=(key,home) if side=="old" else (home,key)
                    closed=_bridge_stock(fetch,old,seed["code"],False)
                    opened=_bridge_stock(fetch,new,seed["code"],True)
                    for end in closed:
                        for start in opened:
                            if (end["wh"] in missing and end["wh"]==start["wh"] and end["unit"]
                                    and end["unit"]==start["unit"] and start["qty"]>0):
                                totals.append((old,new,end,start))
        except Exception:
            warnings.append(f"{key[0]}/{key[1]} okunamadı")
    rank=["Başlangıç","Devir uyumlu","Devir farkı","Transfer adayı","Devir adayı","LOT adayı","Kontrol"]
    records.sort(key=lambda v:(rank.index(v[2]),scopes[v[0]],v[0],v[1]["wh"]))
    lines,links=[],[]
    for key,r,status,delta,note in records:
        scope=f"{key[0]}/{key[1]}"
        doc=r["doc"] if r["opens"]==1 else (f'{r["opens"]} fiş' if r["opens"] else None)
        bill=r["bill"] if r["bills"]==1 else (f'{r["bills"]} fatura' if r["bills"] else None)
        lines.append([status,scope,r["lot"],r["wh"],round(_amount(r["opening"]),6),
                      round(_amount(r["closing"]),6),delta,r["unit"],doc,bill,
                      round(_amount(r["received"]),6),round(_amount(r["shipped"]),6),
                      r["code"],str(scopes[key][0]),str(scopes[key][1]),note])
        targets={2:dict(kind="iz",ref=r["sl"],no=r["lot"],scope=scope)}
        if r["opens"]==1:
            targets[8]=dict(kind="fis",ref=r["fid"],no=doc,scope=scope)
        if r["bills"]==1:
            targets[9]=dict(kind="fatura",ref=r["bid"],no=bill,scope=scope)
        elif r["bills"]>1:
            targets[9]=dict(kind="iz",ref=r["sl"],no=bill,scope=scope)
        links.append(targets)
    for old,new,end,start in totals:
        source,target=(f"{k[0]}/{k[1]}" for k in (old,new))
        opening,closing=round(_amount(start["qty"]),6),round(_amount(end["qty"]),6)
        lines.append(["Malzeme toplamı",source+" → "+target,"Tüm LOT’lar",end["wh"],opening,closing,
                      round(opening-closing,6),end["unit"],None,None,None,None,seed["code"],
                      str(scopes[old][1]),str(scopes[new][0]),"LOT bağı kurulamadı · stok fişlerinin ambar toplamı"])
        links.append({4:dict(kind="stok",scope=target,ref=start["item"],wh=start["wh"],no=str(opening)),
                      5:dict(kind="stok",scope=source,ref=end["item"],wh=end["wh"],no=str(closing))})
    if len(records)==len(roots):
        warnings.append("Diğer dönemlerde LOT bağlantısı bulunamadı. Önceki LOT kodu veya dağılımı eksik olabilir.")
    return dict(kind="devirlot",ref=ref,no=seed["lot"],bridge=True,warnings=warnings,
        headers=["LOT","Malzeme","Açıklama","Kapsamdaki dönem","Sonuç bulunan dönem"],
        values=[seed["lot"],seed["code"],seed["title"],len(scopes),len({x[0] for x in records}|{k for v in totals for k in v[:2]})],
        columns=["Durum","Firma / dönem","LOT","Ambar","Açılış","Kapanış","Devir farkı","Birim",
                 "Devir fişi","Satış faturası","Alış","Sevk","Malzeme","Başlangıç","Bitiş","Bağlantı"],
        lines=lines,traceLinks=links,related=[])



def _bridge_stock(fetch,key,code,opening):
    """LOT dağılımı kayıpsa yalnız malzeme ve ambar düzeyinde mutabakat göster."""
    f,p=_prefix(*key)
    extra=" AND t.TRCODE=14 AND t.IOCODE IN (1,2)" if opening else ""
    return fetch(f"""SELECT t.STOCKREF item,t.SOURCEINDEX wh,u.CODE unit,
        SUM(CASE WHEN t.IOCODE IN (1,2) THEN 1.0 ELSE -1.0 END
            *t.AMOUNT*COALESCE(NULLIF(t.UINFO2,0),1)/COALESCE(NULLIF(t.UINFO1,0),1)) qty
        FROM {f}_ITEMS i JOIN {p}_STLINE t WITH (READCOMMITTED) ON t.STOCKREF=i.LOGICALREF
        LEFT JOIN {f}_UNITSETL u ON u.UNITSETREF=i.UNITSETREF AND u.MAINUNIT=1
        WHERE i.CODE=? AND t.CANCELLED=0 AND t.STATUS=0 AND t.LPRODSTAT=0
          AND t.LINETYPE NOT IN (2,3,4,7,11) AND t.IOCODE IN (1,2,3,4) AND t.SOURCEINDEX>=0
          AND NOT (t.TRCODE IN (5,10) AND t.STFICHEREF=0) {extra}
        GROUP BY t.STOCKREF,t.SOURCEINDEX,u.CODE OPTION(MAXDOP 2, RECOMPILE)""",(code,))

