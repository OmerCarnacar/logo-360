"""Salt okunur dönem belge listeleri. Fiş ve satır birleştirmeleri referans bazlıdır."""
from datetime import date, timedelta


def documents(fetch, firm, period, kind, first, last, page=0, search="", status="", field="no", summary=False, record=0):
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
    sql = f"""SELECT TOP (50001) h.LOGICALREF rid,h.FICHENO doc,CONVERT(varchar(10),h.DATE_,23) dt,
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
        doc = result[r['rid']]
        if r['related'] and r['related'] not in doc['links']:
            doc['links'].append(r['related'])
        if r['lid'] is not None:
            doc['lines'].append([r['item'],r['unit'],number(r['qty']),number(r['done']),number(r['voidqty']),
                                 number(r['pending']),number(r['net']),r['due'],r['related']])
    for doc in result.values():
        if kind in ('talep','satis','alis'):
            doc['status'] = 'Açık' if any(l[5] for l in doc['lines']) else 'Açık miktar yok'
    if page:
        return {"rows":list(result.values()),"page":page,"total":ids[0]["n"]}
    return list(result.values())

