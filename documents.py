"""Salt okunur dönem belge listeleri. Fiş ve satır birleştirmeleri referans bazlıdır."""
from datetime import date, timedelta


def documents(fetch, firm, period, kind, first, last, page=0, search="", status="", field="no", summary=False, record=0):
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
            extra = "AND l.CANCELLED=0 AND l.LINETYPE IN (0,1,4)"
            if kind=='fatura':
                head,key = 'INVOICE','INVOICEREF'
                joins += f"LEFT JOIN {p}_STFICHE b ON b.LOGICALREF=l.STFICHEREF AND b.CANCELLED=0 "
                link = "b.FICHENO"
            elif kind=='fis':
                where += " AND h.TRCODE NOT IN (1,2,3,6,7,8)"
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


def detail(fetch,firm,period,kind,record,first,last,movement=1):
    f,p=_prefix(firm,period)
    if type(record) is not int or not 1<=record<=2147483647:
        raise ValueError("Geçersiz referans.")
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
    if kind not in ("talep","alis","satis"):
        key="INVOICEREF" if kind=="fatura" else "STFICHEREF"
        for r in fetch(f"""SELECT l.LOGICALREF lid,n.CODE lot,t.AMOUNT qty,u.CODE unit,t.INVENNO wh
            FROM {p}_STLINE l WITH (READCOMMITTED)
            JOIN {p}_SLTRANS t WITH (READCOMMITTED) ON t.STTRANSREF=l.LOGICALREF AND t.CANCELLED=0
            JOIN {p}_SERILOTN n ON n.LOGICALREF=t.SLREF AND n.ITEMREF=t.ITEMREF
            LEFT JOIN {f}_UNITSETL u ON u.LOGICALREF=t.UOMREF
            WHERE l.{key}=? AND l.CANCELLED=0 ORDER BY l.LOGICALREF,t.LOGICALREF OPTION(MAXDOP 2, RECOMPILE)""",(record,)):
            lots.setdefault(r["lid"],[]).append(f"{r['lot']} · {float(r['qty'] or 0):g} {r['unit'] or ''} (Ambar {r['wh']})")
    for line,lid in zip(d["lines"],d.pop("ids")):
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

