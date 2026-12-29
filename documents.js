(()=>{
 const root=document.getElementById('docs'), live=!!root.dataset.live;
 const kinds=new Map(Object.entries({talep:'Talep',alis:'Satınalma siparişi',satis:'Satış siparişi',acik:'Faturalanmamış irsaliye',irsaliye:'İrsaliye',fatura:'Fatura',fis:'Stok fişi'}));
 const production={uretim:'Üretim emirleri',hizli:'Hızlı üretim',giris:'Üretimden giriş fişleri',sarf:'Sarf fişleri',fire:'Fire fişleri'};
 const cards=new Map(Object.entries({iz:'LOT izlenebilirliği',devirlot:'Devir LOT’ları',...production,stok:'Ambar stok bakiyeleri',lot:'LOT bakiyeleri',cari:'Cari bakiyeler',kasa:'Kasa bakiyeleri',banka:'Banka bakiyeleri',cek:'Çekler',senet:'Senetler',hesap:'Hesap planı',hizmet:'Hizmet kartları'}));
 if(live)for(const [key,name] of cards)kinds.set(key,name);
 const head=['Belge','Referans','Fiş no','Tarih','Tür kodu','Cari kodu','Durum','Net tutar','Bağlı belge','Satır'];
 const detail=['Malzeme / hizmet','Birim','Miktar','Karşılanan / sevk','İptal','Kalan','Satır neti','Termin','Bağlı belge'];
 const template='tur;ref;no;tarih;tip;cari;durum;toplam;kod;birim;miktar;karsilanan;iptal;kalan;net;termin;bagli';
 root.innerHTML='<div class="flex"><h2>Belgeler ve hesaplar</h2><button id="dx" class="primary">Excel’e aktar</button></div>'+
 (live?'':'<details><summary>Belge dosyası yükle</summary><p>Her satır bir kalemdir. Türler talep, alis, satis, acik, irsaliye, fatura ve fis. Aynı fişin ilk sekiz alanını her satırda tekrarlayın.</p><pre style="overflow:auto">'+template+'</pre><input id="df" type="file" accept=".txt,.csv,.tsv"></details>')+
 '<div class="flex" style="margin:12px 0">'+(live?'<label>Firma / dönem<select id="dp"><option value="">Seçin</option></select></label>':'')+
 '<label>Liste<select id="dk"></select></label><label>Başlangıç<input id="da" type="date"></label><label>Bitiş<input id="db" type="date"></label>'+
 (live?'<label id="whLabel" style="display:none">Ambar<select id="wh"><option value="-1">Tüm ambarlar</option></select></label><button id="dr" class="primary">Listele</button>':'')+'</div>'+
 '<div class="flex">'+(live?'<select id="dfld" aria-label="Arama alanı"><option value="no">Fiş no / referans</option><option value="customer">Cari kodu</option><option value="item">Malzeme / hizmet</option></select>':'')+'<input id="dq" maxlength="120" type="search" placeholder="'+(live?'Ara ve Enter’a bas':'Fiş, cari veya malzeme ara')+'"><select id="ds" aria-label="Belge durumu"></select><button id="dc">Listeyi temizle</button></div>'+
 '<aside id="dm" role="status"></aside><div id="dt" class="scroll"></div><div class="flex"><button id="dprev">Önceki</button><span id="dn"></span><button id="dnext">Sonraki</button></div>'+
 '<dialog aria-labelledby="docHeading" style="width:96%;border:none;border-radius:12px;color:inherit;padding:18px;max-height:94vh"><div class="flex"><h2 id="docHeading"></h2><button id="done">Excel’e aktar</button><button id="closeDoc">Kapat</button></div><p id="docCaption"></p><div id="docMeta"></div><div id="edges"></div><p id="docInfo" role="status"></p><div id="moveBar"></div><div class="scroll"></div><div class="flex" style="margin-top:12px"><button id="backDoc">← Kaynağa dön</button><div><button id="prevDoc">← Önceki</button> <button id="nextDoc">Sonraki →</button></div></div></dialog>';
 const el=id=>root.querySelector('#'+id),dialog=root.querySelector('dialog');
 let data=[],view=[],page=0,version=0;
 if(!live)el('dk').add(new Option('Tüm belgeler',''));
 for(const [id,title] of kinds)el('dk').add(new Option(title,id));
 const voucherNames={lotliste:'Malzeme LOT bakiyeleri',kasafis:'Kasa fişi',bankafis:'Banka hareketi',carifis:'Cari hareket',muhfis:'Muhasebe fişi'};
 for(const [id,label] of Object.entries(voucherNames))kinds.set(id,label);
 function header(d){return [kinds.get(d.kind),String(d.ref),d.no,d.date,d.typ,d.customer,d.status,d.amount,d.links.join(', '),d.lines?.length??d.lineCount]}
 const extra=['Açıklama','Ambar','Birim fiyat','LOT / seri ve miktar'];
 const lineHead=d=>d.columns||(d.related?[...detail,...extra]:detail);
 function download(docs){
  if(docs[0].headers){
   const d=docs[0],sheets=[[kinds.get(d.kind),d.headers,docs.map(x=>x.values)]];
   if(live&&(['stok','lot','lotliste','iz','devirlot'].includes(d.kind)||production[d.kind])){
    sheets.push(['Seçim',['Firma ve dönem','Başlangıç','Bitiş'],[[d.scopeName||el('dp').selectedOptions[0].text,d.range?.[0]||el('da').value,d.range?.[1]||el('db').value]]])
   }
   if(d.warnings?.length)sheets.push(['Uyarılar',['Kapsam ve sınırlamalar'],d.warnings.map(text=>[text])]);
   if(d.columns)sheets.push([d.kind==='lotliste'?'LOT listesi':d.voucher?'Fiş satırları':'Hareketler',[d.traceLinks?'Başlangıç LOT’u':production[d.kind]?d.headers[0]:d.voucher?'Fiş / hareket':'Kod',...d.columns],d.lines.map(r=>[d.no,...r])]);
   excelFile('LOGO-360-'+d.kind,sheets);return
  }
  excelFile('LOGO-360-Belgeler',[['Belgeler',head,docs.map(header)],['Fiş satırları',[...head.slice(0,6),'Sıra',...lineHead(docs[0])],docs.flatMap(d=>d.lines.map((line,i)=>[...header(d).slice(0,6),i+1,...line]))]])
 }
 function table(parent,labels){
  const t=document.createElement('table');parent.replaceChildren(t);parent.scrollTop=0;
  const h=t.createTHead().insertRow();
  for(const label of labels){const th=document.createElement('th');th.textContent=label;h.append(th)}
  const body=t.createTBody();
  return row=>{const tr=body.insertRow();for(const v of row)tr.insertCell().textContent=typeof v==='number'?v.toLocaleString('tr-TR',{maximumFractionDigits:6}):v??'—';return tr}
 }
 let stack=[],ticket=0,loadDoc=async d=>d;
 function traceControls(d,panel){
  const frame=stack.at(-1);
  const filters=d.bridge?[['Tümü',null],['Devir',['Devir uyumlu','Devir farkı','Devir adayı','Malzeme toplamı']],['Transfer adayları',['Transfer adayı']],['İncele',['Kontrol','LOT adayı','Devir farkı','Devir adayı','Malzeme toplamı']]]:[['Tümü',null],['Geri · Sarf ve fire',['Sarf','Fire']],['İleri · Mamuller',['Mamul','Sonraki sarf']],['Satış ve sevk',['Satış','Sevk','Kontrol','Olası satış','Olası sevk']],['İadeler',['İade','İade irsaliyesi']]];
  const bar=document.createElement('div');bar.className='flex';panel.append(bar);
  const search=document.createElement('input');search.type='search';
  search.placeholder=d.bridge?'Firma, dönem, LOT veya fiş':'Emir, müşteri, fatura veya LOT';search.value=frame.q||'';
  search.setAttribute('aria-label','İzleme sonuçlarında ara');
  const apply=document.createElement('button');apply.textContent='Filtrele';
  apply.onclick=()=>{frame.q=search.value.trim();frame.tracePage=0;frame.filter=0;frame.offset=0;show(d)};
  search.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();apply.click()}};
  const reset=document.createElement('button');reset.textContent='Temizle';reset.onclick=()=>{search.value='';apply.click()};
  const all=d.lines.map((_,i)=>i).filter(i=>!frame.q||norm(d.lines[i].join(' ')).includes(norm(frame.q)));
  const selected=frame.filter??0;
  let indices=all;
  for(const [j,[title,types]] of filters.entries()){
   const hits=types?all.filter(i=>types.includes(d.lines[i][0])):all;
   if(j===selected)indices=hits;
   const b=document.createElement('button');b.textContent=title+' ('+hits.length+')';
   b.disabled=!hits.length;b.className=j===selected?'primary':'';
   b.setAttribute('aria-pressed',String(j===selected));
   b.onclick=()=>{frame.filter=j;frame.tracePage=0;frame.offset=0;show(d)};
   bar.append(b)
  }
  bar.append(search,apply);if(frame.q)bar.append(reset);
  const page=Math.min(frame.tracePage||0,Math.max(0,Math.ceil(indices.length/200)-1));
  if(indices.length>200)for(const n of [-1,1]){
   const b=document.createElement('button');b.textContent=n<0?'← Önceki 200':'Sonraki 200 →';
   b.disabled=page+n<0||(page+n)*200>=indices.length;
   b.onclick=()=>{frame.tracePage=page+n;frame.offset=0;show(d)};bar.append(b)
  }
  const guidance=d.bridge?'LOT numarası ilgili firma ve dönemi açar. Devir farkı yeni açılıştan eski kapanış çıkarılarak hesaplanır. Adaylar kesin bağlantı değildir. ':'Seçili dönemin tüm ambarları · Aynı emir, bire bir hammadde dağılımını kanıtlamaz. Sonraki aşama için LOT’a tıklayın. ';
  el('docInfo').textContent=guidance+(d.warnings?.join(' · ')||'')+' '+(indices.length>200?'Sayfa '+(page+1)+' / '+Math.ceil(indices.length/200):'');
  el('done').disabled=!indices.length;
  el('done').textContent='Seçili görünümü Excel’e aktar';
  el('done').onclick=()=>download([{...d,lines:indices.map(i=>d.lines[i])}]);
  return new Set(indices.slice(page*200,page*200+200))
 }
 const labels=['Tarih','Ambar','Cari kodu','Cari adı','Net tutar','Tür kodu'];
 function show(d){
  const card=!!d.headers,isLots=d.kind==='lotliste';
  el('docHeading').textContent=kinds.get(d.kind)+' · '+d.no+(card?'':' · '+d.status);
  const caption=live?d.scopeName:'Yerel dosya';
  const outside=live&&(!card||production[d.kind])&&(d.date<d.range[0]||d.date>d.range[1]);
  el('docCaption').textContent=caption+(outside?' · Bağlı fiş liste tarihleri dışında':'');
  const meta=el('docMeta');meta.replaceChildren();
  const fields=card?d.headers:labels;
  const values=card?d.values:[d.date,d.dest!=null&&d.typ===25?d.warehouse+' → '+d.dest:d.warehouse,d.customer,d.customerName,d.amount,d.typ];
  fields.forEach((key,i)=>{
   if(values[i]==null||values[i]==='')return;
   const pair=document.createElement('span'),label=document.createElement('small'),v=document.createElement('strong');
   label.textContent=key;v.textContent=typeof values[i]==='number'?values[i].toLocaleString('tr-TR',{maximumFractionDigits:6}):values[i];
   pair.append(label,v);meta.append(pair)
  });
  const panel=el('edges');panel.replaceChildren();
  if(d.kind==='iz'){
   const b=document.createElement('button');b.className='primary';b.textContent='Firmalar ve dönemler arasında izle';
   b.onclick=()=>{const link={kind:'devirlot',ref:d.ref,no:d.no};visit(link,[...stack,{doc:link,group:[link]}])};
   panel.append(b)
  }
  if(d.trace?.length){
   const select=document.createElement('select');select.setAttribute('aria-label','İzlenecek LOT');
   d.trace.forEach((v,i)=>select.add(new Option(v.no,i)));
   const b=document.createElement('button');b.className='primary';b.textContent='LOT’u ileri ve geri izle';
   b.onclick=()=>{const link=d.trace[select.selectedIndex];visit(link,[...stack,{doc:link,group:d.trace}])};
   const previous=stack.at(-2)?.doc;
   const match=d.trace.findIndex(v=>previous?.kind==='iz'&&previous.ref===v.ref);
   if(match>=0)select.selectedIndex=match;
   if(d.trace.length>1)panel.append(select);panel.append(b)
  }
  if(d.related?.length){
   const title=document.createElement('strong');title.textContent='Bağlı belgeler';panel.append(title);
   for(const link of d.related){
    const b=document.createElement('button');b.textContent=link.kind==='lotliste'?'LOT bakiyelerini aç':kinds.get(link.kind)+' · '+link.no+' · '+link.date;
    b.onclick=()=>visit(link,stack.concat([{doc:link,group:d.related}]));
    panel.append(b)
   }
  }
  const note=production[d.kind]?(d.targetCol===1?'Seçili dönemdeki tüm gerçekleşen satırlar · Fiş numarasıyla açın':'Fişin tüm satırları · LOT koduyla seçili tarih aralığındaki hareketleri açın'):isLots?'LOT listesi':d.voucher?'Fiş / hareket satırları':card?(d.kind==='cek'||d.kind==='senet'?'Bordro hareketleri · tüm dönem':'Seçilen aralıktaki hareketler'):'Fiş satırları';
  el('docInfo').textContent=note+' · '+d.lines.length+(d.related&&!card&&!d.related.length?' · Bağlı belge bulunamadı.':'');
  const bar=el('moveBar');bar.replaceChildren();
  el('done').disabled=false;el('done').textContent='Excel’e aktar';
  if(d.movementCount>200){
   el('done').textContent='Bu hareket sayfasını Excel’e aktar';
   const pages=Math.ceil(d.movementCount/200);
   for(const delta of [-1,1]){
    const button=document.createElement('button');button.textContent=delta<0?'← Önceki hareketler':'Sonraki hareketler →';
    button.disabled=delta<0?d.movement===1:d.movement>=pages;
    button.onclick=()=>visit(stack.at(-1).doc,stack,d.movement+delta);
    bar.append(button)
   }
   el('docInfo').textContent=note+' · '+d.movementCount+' hareket · Sayfa '+d.movement+' / '+pages+' · Bağlantılar ve hareket çıktısı bu sayfaya aittir.'
  }
  if(isLots)el('done').textContent='LOT sayfasını Excel’e aktar';
  if(d.kind==='stok'||d.kind==='lot'){
   el('docInfo').textContent+=' · Fişe bağlı hareketlerde numaraya tıklayın.';
   if(d.targets.includes(null))el('docInfo').textContent+=' Bağlantısız hareketler de bakiyeye dahildir.';
  }
  if(!live&&d.links.length)el('docInfo').textContent+=' · Bağlı belge '+d.links.join(', ');
  const add=table(dialog.querySelector('.scroll'),lineHead(d));
  el('done').onclick=()=>download([d]);
  const visible=d.traceLinks?traceControls(d,panel):null;
  let chosen=null;const targets=d.targets?.filter(Boolean);
  d.lines.forEach((row,i)=>{
   if(visible&&!visible.has(i))return;
   const tr=add(row);
   if(visible){
    for(const [col,link] of Object.entries(d.traceLinks[i])){
     const btn=document.createElement('button');btn.textContent=link.no;btn.title=kinds.get(link.kind);
     btn.onclick=()=>{
      stack.at(-1).offset=dialog.querySelector('.scroll').scrollTop;
      const group=d.traceLinks.map(m=>m[col]).filter(Boolean);
      visit(link,[...stack,{doc:link,group}])
     };
     tr.cells[col].replaceChildren(btn)
    }
    if(d.bridge?['Başlangıç','Devir uyumlu'].includes(row[0]):row[1]===d.no)tr.style.background='#e5f6f1';
    if(row[0].startsWith('Olası')||row[0]==='Kontrol'||row[0].endsWith('adayı')||row[0]==='Devir farkı'||row[0]==='Malzeme toplamı')tr.style.background='#fff0ce';
    return
   }
   if((d.voucher&&row[0]===d.ref)||(d.ids&&d.ids[i]===stack.at(-1).doc.line)||(production[d.kind]&&row[9]===stack.at(-1).doc.stockLine)){
    chosen=tr;tr.style.background='#d8f4ea';tr.style.fontWeight='600';
   }
   if(!d.targets?.[i])return;
   const link=d.targets[i],b=document.createElement('button');
   b.textContent=link.no||'Hareket #'+link.ref;b.title=link.kind==='lot'?'LOT hareketlerini aç':'Fiş ayrıntısını aç';
   tr.cells[d.targetCol??1].replaceChildren(b);tr.className='docRow';
   tr.onclick=()=>{
    stack.at(-1).offset=dialog.querySelector('.scroll').scrollTop;
    visit(link,[...stack,{doc:link,group:targets}])
   }
  });
  dialog.querySelector('.scroll').scrollLeft=0;
  const {group,doc}=stack.at(-1),index=group.indexOf(doc);
  el('backDoc').hidden=stack.length===1;
  el('prevDoc').disabled=index<=0;el('nextDoc').disabled=index<0||index>=group.length-1;
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
  const scroller=dialog.querySelector('.scroll');
  scroller.scrollTop=stack.at(-1).offset||0;
  if(chosen)scroller.scrollTop=Math.max(0,chosen.offsetTop-scroller.clientHeight/2)
 }
 async function visit(doc,path,movement=1){
  const id=++ticket,v=version;
  const target=dialog.open?el('docInfo'):el('dm'),old=target.textContent;
  target.textContent='Ayrıntı okunuyor…';
  try{
   const scope=doc.scope||path.at(-1).scope||path.at(-2)?.scope||(live?el('dp').value:'');
   const result=await loadDoc(doc,movement,scope);
   if(id!==ticket||v!==version)return;
   target.textContent=old.startsWith('Ayrıntı okunuyor')?'Liste hazır.':old;
   stack=path;const frame=stack.at(-1);frame.scope=scope;if(frame.movement!==movement)frame.offset=0;frame.movement=movement;show(result)
  }catch(e){if(id===ticket&&v===version)target.textContent=e.message}
 }
 function openDoc(d){visit(d,[{doc:d,group:view}])}
 function step(n){
  const {doc,group}=stack.at(-1),next=group[group.indexOf(doc)+n];
  if(next)visit(next,[...stack.slice(0,-1),{doc:next,group}])
 }
 el('backDoc').onclick=()=>visit(stack.at(-2).doc,stack.slice(0,-1),stack.at(-2).movement);
 el('prevDoc').onclick=()=>step(-1);el('nextDoc').onclick=()=>step(1);
 dialog.onclose=()=>{ticket++;stack=[]};
 function draw(){
  const add=table(el('dt'),['Ayrıntı',...(view[0]?.headers||head)]);
  for(const d of view.slice(page,page+60)){
   const btn=document.createElement('button');btn.textContent=d.kind==='devirlot'?'Devir izini aç':d.kind==='iz'?'İleri / geri izle':d.headers?'Hareketler':'Satırlar';btn.onclick=()=>openDoc(d);
   const tr=add(['',...(d.values||header(d))]);tr.cells[0].append(btn);tr.className='docRow';tr.onclick=e=>{if(!e.target.closest('button'))openDoc(d)}
  }
  el('dn').textContent=(view.length?page+1:0)+'–'+Math.min(page+60,view.length)+' / '+view.length+' kayıt';
  el('dprev').disabled=page===0;el('dnext').disabled=page+60>=view.length;el('dx').disabled=!view.length
 }
 const norm=x=>x.toLocaleLowerCase('tr').replaceAll('ı','i');
 function filter(){
  const q=norm(el('dq').value.trim()),k=el('dk').value,s=el('ds').value,a=el('da').value,b=el('db').value;
  view=data.filter(d=>(!k||d.kind===k)&&(!s||d.status===s)&&(!a||d.date>=a)&&(!b||d.date<=b)&&(!q||norm(header(d).join(' ')+' '+d.lines.join(' ')).includes(q)));
  page=0;draw()
 }
 function set(rows,msg){
  version++;dialog.close();data=rows;el('dq').value='';
  el('ds').replaceChildren(new Option('Tüm durumlar',''),...[...new Set(rows.map(d=>d.status))].map(s=>new Option(s,s)));
  el('dm').textContent=msg||rows.length+' fiş yüklendi. Excel tüm filtrelenmiş fişleri ve bu fişlerin bütün kalemlerini içerir.';filter()
 }
 function clear(){
  if(!live){el('df').value=el('da').value=el('db').value=el('dk').value=''}
  set([],live?'Firma, dönem, belge türü ve tarih aralığı seçin.':'Dosya yükleyin veya yerel SQL raporunu açın.')
 }
 el('closeDoc').onclick=()=>dialog.close();el('dc').onclick=clear;
 el('dprev').onclick=()=>{page-=60;draw()};el('dnext').onclick=()=>{page+=60;draw()};
 el('dx').onclick=()=>download(view);
 el('dq').oninput=el('ds').onchange=filter;
 el('dk').onchange=el('da').onchange=el('db').onchange=live?clear:filter;
 document.addEventListener('planchange',clear);clear();
 if(live){
  let active=null,abort=null;
  function reset(){
   abort?.abort();active=null;clear();
   const k=el('dk').value;
   const financial=cards.has(k),inventory=k==='lot'||k==='stok';
   el('whLabel').style.display=inventory||production[k]||k==='iz'||k==='devirlot'?'grid':'none';
   el('dfld').hidden=financial&&k!=='iz'&&k!=='devirlot';
   const fields=k==='devirlot'?[['LOT kodu','no'],['Malzeme','item']]:k==='iz'?[['LOT kodu','no'],['Malzeme','item'],['Satış faturası','invoice'],['Müşteri','customer']]:[['Fiş no / referans','no'],['Cari kodu','customer'],['Malzeme / hizmet','item']];
   el('dfld').replaceChildren(...fields.map(([label,v])=>new Option(label,v)));
   el('dq').placeholder=financial?(k==='cek'||k==='senet'?'Portföy, seri no veya banka':'Kod veya açıklama'):'Ara ve Enter’a bas';
   if(financial)el('dm').textContent=explain(k);
   if(inventory)el('dq').placeholder=k==='lot'?'Malzeme kodu, adı veya LOT':'Malzeme kodu veya adı';
   if(k==='devirlot')el('dq').placeholder='Açılış LOT’u veya malzeme';
   if(k==='iz')el('dq').placeholder='Ara veya son satışları listele';
   if(production[k])el('dq').placeholder='Emir, fiş, malzeme veya LOT';
   const states=inventory?['Bakiyeli','Negatif']:['talep','alis','satis'].includes(k)?['Açık','Açık miktar yok']:k==='irsaliye'?['Faturalanmamış','Faturalı','Bağlantıyı inceleyin']:[];
   if(k==='lot')states.push('Fiş satırı eksik');
   for(const state of states)el('ds').add(new Option(state,state));
   el('ds').hidden=!states.length;el('dfld').value='no';el('dfld').options[1].disabled=k==='talep'
  }
  function explain(k){
   if(k==='devirlot')return 'Gerçekleşen devir girişleri · Tüm açılışları listeleyin veya arama alanını seçin. Devir izini açarak dönemleri ve diğer firmaları karşılaştırın.';
   if(k==='iz')return 'Arama boşsa son 30 satış faturasının LOT’ları gelir. Tarih ve ambar listeyi sınırlar. Ayrıntı tüm dönemi ve ambarları kapsar. Faturadan hammaddeye veya sarftan müşteriye geçmek için LOT seçin.';
   if(production[k])return 'Tarih filtresi '+(k==='uretim'||k==='hizli'?'emir':'fiş')+' tarihine uygulanır. Ambar ve arama filtreleri listeyi daraltır. Ayrıntıda tüm gerçekleşen satırlar ana birimde gösterilir. Plan ve iptal fişleri hariçtir.';
   if(k==='stok'||k==='lot')return 'Miktarlar ana birimdedir. Önceki bakiye başlangıç gününden önceki hareketlerdir. Son bakiye = önceki + giriş − çıkış. '+(k==='lot'?'LOT hareketleri esas alınır. Fiş satırı eksik sütunu referansı olmayan kayıt sayısıdır.':'LOT izlenen malzemede Hareketler üzerinden LOT bakiyelerini açabilirsiniz.');
   if(k==='kasa'||k==='banka')return 'Önceki bakiye dönem başından başlangıç gününe kadar olan tutardır. Son bakiye önceki bakiye + borç − alacak olarak hesaplanır. Hareketlerden fiş numarasına tıklayın. Tutarlar yerel para birimindedir (TL).';
   if(k==='cari'||k==='hesap')return 'Bakiyeler dönem başından bitiş tarihine kadar borç eksi alacaktır. Hareketler seçili aralıkla sınırlıdır.'+(k==='hesap'?' Pasif ve hareketsiz hesaplar dahildir. Her hesap yalnız doğrudan kendi hareketlerini içerir.':'');
   if(k==='cek'||k==='senet')return 'Tarih aralığı vadeye uygulanır. Durum günceldir. Ayrıntıda dönem içindeki tüm bordro hareketleri gösterilir.';
   if(k==='hizmet')return 'Tüm hizmet kartları gösterilir. Tarih filtresi yalnız kart hareketlerine uygulanır.';
   return 'Excel tüm filtrelenmiş fişleri ve kalemlerini içerir.'
  }
  const get=async (path,signal)=>{const r=await fetch((root.dataset.api||'/api/carry-docs')+path,{signal});const v=await r.json();if(!r.ok)throw Error(v.detail||'Okuma başarısız.');return v};
  get('').then(rows=>rows.forEach(r=>{
   const opt=new Option(r.firm+' / '+r.period+' · '+r.name,r.firm+'/'+r.period);
   opt.dataset.beg=r.beg||'';opt.dataset.finish=r.finish||'';el('dp').add(opt)
  })).catch(()=>el('dm').textContent='Dönemler okunamadı. Oturumu kontrol edin.');
  el('wh').onchange=reset;
  el('dp').onchange=()=>{
   const source=el('dp').value;
   el('wh').replaceChildren(new Option('Tüm ambarlar','-1'));
   if(source)get('/'+source+'/ambarlar?'+new URLSearchParams({first:el('dp').selectedOptions[0].dataset.beg,last:el('dp').selectedOptions[0].dataset.finish})).then(rows=>{
    if(source!==el('dp').value)return;
    el('wh').replaceChildren(new Option('Tüm ambarlar','-1'),...rows.map(r=>new Option(r.nr+' · '+r.title,r.nr)))
   }).catch(()=>{if(source===el('dp').value)el('dm').textContent='Ambar tanımları alınamadı. Tüm ambarlar listelenebilir.'});
   const opt=el('dp').selectedOptions[0];
   el('da').value=opt.dataset.beg||'';el('db').value=opt.dataset.finish||'';reset()
  };
  el('dk').onchange=el('da').onchange=el('db').onchange=el('dc').onclick=reset;
  reset();
  function query(){
   const p=el('dp').value,a=el('da').value,b=el('db').value;
   if(!p||!a||!b||a>b)return null;
   return '/'+p+'/'+el('dk').value+'?'+new URLSearchParams({first:a,last:b,wh:el('wh').value,search:el('dq').value.trim(),field:el('dfld').value,status:el('ds').value})
  }
  function invalidate(){
   abort?.abort();version++;active=null;view=[];page=0;draw();dialog.close();
   el('dm').textContent='Aramak için Enter’a basın veya Listele’yi seçin.'
  }
  loadDoc=async(d,movement,scope)=>{
   const opt=[...el('dp').options].find(o=>o.value===scope);
   if(!opt)throw Error('Firma veya dönem bu oturumda seçilmemiş.');
   const local=scope===el('dp').value;
   const first=local?el('da').value:opt.dataset.beg,last=local?el('db').value:opt.dataset.finish;
   const result=await get('/'+scope+'/'+d.kind+'/detail/'+d.ref+'?'+new URLSearchParams({first,last,movement,wh:d.wh??-1,lot:d.lot??0}));
   result.scopeName=opt.text;
   result.range=result.traceLinks?[opt.dataset.beg,opt.dataset.finish]:[first,last];
   return result
  };
  async function request(n){
   const path=query(),previous=active;
   if(!n&&active?.total>50000&&(['stok','lot','iz','devirlot'].includes(el('dk').value)||production[el('dk').value])){
    el('dm').textContent='50.000 kayıt aşıldı. Excel için ambar, malzeme veya LOT filtresi kullanın.';return
   }
   if(!path){invalidate();el('dm').textContent='Firma, dönem ve geçerli tarihler seçin.';return}
   abort?.abort();abort=new AbortController();ticket++;
   const current=++version;
   el('dm').textContent=n?'Kayıtlar okunuyor…':'Filtrelenen kayıtlar Excel için hazırlanıyor…';
   el('dx').disabled=el('dprev').disabled=el('dnext').disabled=true;
   try{
    const result=await get(path+'&page='+n,abort.signal);
    if(current!==version)return;
    if(!n){download(result);el('dm').textContent=result.length+' kayıt Excel’e aktarıldı.';return}
    if(n>1&&!result.total)return request(1);
    active=result;view=result.rows;page=0;draw();
    const start=(n-1)*60;
    el('dn').textContent=(result.total?start+1:0)+'–'+(start+view.length)+' / '+result.total+' kayıt';
    el('dm').textContent=result.total+' kayıt bulundu. '+explain(el('dk').value)
   }catch(e){
    if(current!==version)return;
    if(!previous){view=[];draw()}
    el('dm').textContent=e.message+(previous?' Önceki liste korunuyor.':'')
   }finally{
    if(current===version){
     el('dx').disabled=!view.length;
     el('dprev').disabled=!active||active.page<=1;
     el('dnext').disabled=!active||active.page*60>=active.total
    }
   }
  }
  el('dr').onclick=el('ds').onchange=()=>{invalidate();request(1)};
  el('dq').oninput=el('dfld').onchange=invalidate;
  el('dq').onkeydown=e=>{if(e.key==='Enter')request(1)};
  el('dprev').onclick=()=>request(active.page-1);el('dnext').onclick=()=>request(active.page+1);
  el('dx').onclick=()=>active.total===view.length&&view.every(d=>d.lines)?download(view):request(0)
 }else{
  if(embeddedDocs!==null)set(embeddedDocs);
  el('df').onchange=async()=>{
   const file=el('df').files[0];if(!file)return;
   clear();const current=version;
   try{
    const lines=(await file.text()).trim().split(/\r?\n/),sep=lines[0].includes('\t')?'\t':';';
    if(lines.shift().split(sep).join(';')!==template||!lines.length||lines.length>50000)throw Error('Başlığı ve 1–50.000 satır sınırını kontrol edin.');
    const groups=new Map();
    for(const [i,row] of lines.entries()){
     const fail=()=>{throw Error((i+2)+'. satırdaki alanları ve fiş bilgilerini kontrol edin.')};
     const num=x=>{if(!x)return null;if(!/^[+-]?\d+([.,]\d+)?$/.test(x)||!Number.isFinite(+x.replace(',','.')))fail();return +x.replace(',','.')};
     const fields=row.split(sep).map(s=>s.trim()),[kind,ref,no,date,typ,customer,status,total,item,unit,qty,done,cancel,left,net,due,link]=fields;
     const valid=x=>/^\d{4}-\d\d-\d\d$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString().slice(0,10)===x;
     if(fields.length!==17||!kinds.has(kind)||!ref||!no||!valid(date)||!status||(due&&!valid(due))||row.includes('"'))fail();
     const key=JSON.stringify([kind,ref]),signature=JSON.stringify(fields.slice(0,8));
     const d=groups.get(key)||{kind,ref,no,date,typ,customer,status,amount:num(total),signature,links:[],lines:[]};
     if(signature!==d.signature)fail();
     if(link&&!d.links.includes(link))d.links.push(link);
     d.lines.push([item,unit,num(qty),num(done),num(cancel),num(left),num(net),due,link]);groups.set(key,d)
    }
    if(current===version)set([...groups.values()])
   }catch(e){if(current===version)set([],e.message)}
  }
 }
})();
