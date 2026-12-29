"""Salt okunur dönem belge listeleri. Fiş ve satır birleştirmeleri referans bazlıdır."""
from datetime import date, timedelta


def documents(fetch, firm, period, kind, first, last):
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
    sql = f"""SELECT TOP (50001) h.LOGICALREF rid,h.FICHENO doc,CONVERT(varchar(10),h.DATE_,23) dt,
       {code} typ,{client} customer,{state} stat,{link} related,{total} amount,
       l.LOGICALREF lid,{item} item,u.CODE unit,l.AMOUNT qty,{shipped} done,
       {void} voidqty,{left} pending,{value} net,CONVERT(varchar(10),{due},23) due
       FROM {p}_{head} h WITH (READCOMMITTED)
       LEFT JOIN {p}_{lines} l WITH (READCOMMITTED) ON l.{key}=h.LOGICALREF {extra}
       {joins}
       LEFT JOIN {f}_ITEMS i ON i.LOGICALREF={ref}
       LEFT JOIN {f}_UNITSETL u ON u.LOGICALREF=l.UOMREF
       WHERE {where} ORDER BY h.DATE_ DESC,h.LOGICALREF DESC,{order} OPTION(MAXDOP 2)"""
    rows = fetch(sql, (start,end+timedelta(days=1)))
    if len(rows)>50000:
        raise ValueError("50.000 satır aşıldı. Tarih aralığını daraltın.")
    result = {}
    def number(x):
        return float(x) if x is not None else None
    for r in rows:
        doc = result.setdefault(r['rid'],dict(kind=kind,ref=r['rid'],no=r['doc'],date=r['dt'],
            typ=r['typ'],customer=r['customer'],amount=number(r['amount']),status=r['stat'],links=[],lines=[]))
        if r['related'] and r['related'] not in doc['links']:
            doc['links'].append(r['related'])
        if r['lid'] is not None:
            doc['lines'].append([r['item'],r['unit'],number(r['qty']),number(r['done']),number(r['voidqty']),
                                 number(r['pending']),number(r['net']),r['due'],r['related']])
    for doc in result.values():
        if kind in ('talep','satis','alis'):
            doc['status'] = 'Açık' if any(l[5] for l in doc['lines']) else 'Açık miktar yok'
    return list(result.values())

