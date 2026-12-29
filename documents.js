(()=>{
 const root=document.getElementById('docs'), live=!!root.dataset.live;
 const kinds=new Map(Object.entries({talep:'Talep',alis:'Satınalma siparişi',satis:'Satış siparişi',acik:'Faturalanmamış irsaliye',irsaliye:'İrsaliye',fatura:'Fatura',fis:'Stok fişi'}));
 const head=['Belge','Referans','Fiş no','Tarih','Tür kodu','Cari kodu','Durum','Net tutar','Bağlı belge','Satır'];
 const detail=['Malzeme / hizmet','Birim','Miktar','Karşılanan / sevk','İptal','Kalan','Satır neti','Termin','Bağlı belge'];
 const template='tur;ref;no;tarih;tip;cari;durum;toplam;kod;birim;miktar;karsilanan;iptal;kalan;net;termin;bagli';
 root.innerHTML='<div class="flex"><h2>Belgeler ve açık miktarlar</h2><button id="dx" class="primary">Excel’e aktar</button></div>'+
 (live?'':'<details><summary>Belge dosyası yükle</summary><p>Her satır bir kalemdir. Türler talep, alis, satis, acik, irsaliye, fatura ve fis. Aynı fişin ilk sekiz alanını her satırda tekrarlayın.</p><pre style="overflow:auto">'+template+'</pre><input id="df" type="file" accept=".txt,.csv,.tsv"></details>')+
 '<div class="flex" style="margin:12px 0">'+(live?'<label>Firma / dönem<select id="dp"><option value="">Seçin</option></select></label>':'')+
 '<label>Belge türü<select id="dk"></select></label><label>Başlangıç<input id="da" type="date"></label><label>Bitiş<input id="db" type="date"></label>'+
 (live?'<button id="dr" class="primary">Listele</button>':'')+'</div>'+
 '<div class="flex">'+(live?'<select id="dfld" aria-label="Arama alanı"><option value="no">Fiş no / referans</option><option value="customer">Cari kodu</option><option value="item">Malzeme / hizmet</option></select>':'')+'<input id="dq" maxlength="120" type="search" placeholder="'+(live?'Ara ve Enter’a bas':'Fiş, cari veya malzeme ara')+'"><select id="ds" aria-label="Belge durumu"></select><button id="dc">Listeyi temizle</button></div>'+
 '<aside id="dm" role="status"></aside><div id="dt" class="scroll"></div><div class="flex"><button id="dprev">Önceki</button><span id="dn"></span><button id="dnext">Sonraki</button></div>'+
 '<dialog style="width:94%;border:none;border-radius:12px;color:inherit"><div class="flex"><h2></h2><button id="done">Bu fişi Excel’e aktar</button><button id="closeDoc">Kapat</button></div><div class="scroll"></div></dialog>';
 const el=id=>root.querySelector('#'+id),dialog=root.querySelector('dialog');
 let data=[],view=[],page=0,version=0;
 if(!live)el('dk').add(new Option('Tüm belgeler',''));
 for(const [id,title] of kinds)el('dk').add(new Option(title,id));
 function header(d){return [kinds.get(d.kind),String(d.ref),d.no,d.date,d.typ,d.customer,d.status,d.amount,d.links.join(', '),d.lines?.length??d.lineCount]}
 function download(docs){
  excelFile('LOGO-360-Belgeler',[['Belgeler',head,docs.map(header)],['Fiş satırları',[...head.slice(0,6),'Sıra',...detail],docs.flatMap(d=>d.lines.map((line,i)=>[...header(d).slice(0,6),i+1,...line]))]])
 }
 function table(parent,labels){
  const t=document.createElement('table');parent.replaceChildren(t);parent.scrollTop=0;
  const h=t.createTHead().insertRow();
  for(const label of labels){const th=document.createElement('th');th.textContent=label;h.append(th)}
  const body=t.createTBody();
  return row=>{const tr=body.insertRow();for(const v of row)tr.insertCell().textContent=typeof v==='number'?v.toLocaleString('tr-TR',{maximumFractionDigits:6}):v??'—';return tr}
 }
 function show(d){
  dialog.querySelector('h2').textContent=kinds.get(d.kind)+' · '+d.no+' · '+d.status;
  const add=table(dialog.querySelector('.scroll'),detail);
  d.lines.forEach(add);el('done').onclick=()=>download([d]);dialog.showModal()
 }
 let openDoc=d=>show(d);
 function draw(){
  const add=table(el('dt'),['Ayrıntı',...head]);
  for(const d of view.slice(page,page+60)){
   const btn=document.createElement('button');btn.textContent='Satırlar';btn.onclick=()=>openDoc(d,btn);
   add(['',...header(d)]).cells[0].append(btn)
  }
  el('dn').textContent=(view.length?page+1:0)+'–'+Math.min(page+60,view.length)+' / '+view.length+' fiş';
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
   const states=['talep','alis','satis'].includes(k)?['Açık','Açık miktar yok']:k==='irsaliye'?['Faturalanmamış','Faturalı','Bağlantıyı inceleyin']:[];
   for(const state of states)el('ds').add(new Option(state,state));
   el('ds').hidden=!states.length;el('dfld').value='no';el('dfld').options[1].disabled=k==='talep'
  }
  const get=async (path,signal)=>{const r=await fetch('/api/carry-docs'+path,{signal});const v=await r.json();if(!r.ok)throw Error(v.detail||'Okuma başarısız.');return v};
  get('').then(rows=>rows.forEach(r=>el('dp').add(new Option(r.firm+' / '+r.period+' · '+r.name,r.firm+'/'+r.period)))).catch(()=>el('dm').textContent='Dönemler okunamadı. Oturumu kontrol edin.');
  el('dp').onchange=el('dk').onchange=el('da').onchange=el('db').onchange=el('dc').onclick=reset;
  reset();
  function query(){
   const p=el('dp').value,a=el('da').value,b=el('db').value;
   if(!p||!a||!b||a>b)return null;
   return '/'+p+'/'+el('dk').value+'?'+new URLSearchParams({first:a,last:b,search:el('dq').value.trim(),field:el('dfld').value,status:el('ds').value})
  }
  function invalidate(){
   abort?.abort();version++;active=null;view=[];page=0;draw();dialog.close();
   el('dm').textContent='Aramak için Enter’a basın veya Listele’yi seçin.'
  }
  openDoc=async(d,btn)=>{
   if(d.lines)return show(d);
   const current=version;
   btn.disabled=true;btn.textContent='Okunuyor…';
   try{
    const rows=await get(query()+'&page=0&record='+d.ref);
    if(current!==version)return;
    if(!rows.length)throw Error('Fiş değişmiş olabilir. Listeyi yenileyin.');
    show(rows[0])
   }catch(e){if(current===version)el('dm').textContent=e.message}
   finally{btn.disabled=false;btn.textContent='Satırlar'}
  };
  async function request(n){
   const path=query(),previous=active;
   if(!path){invalidate();el('dm').textContent='Firma, dönem ve geçerli tarihler seçin.';return}
   abort?.abort();abort=new AbortController();
   const current=++version;
   el('dm').textContent=n?'Fişler okunuyor…':'Filtrelenen tüm fişler Excel için hazırlanıyor…';
   el('dx').disabled=el('dprev').disabled=el('dnext').disabled=true;
   try{
    const result=await get(path+'&page='+n,abort.signal);
    if(current!==version)return;
    if(!n){download(result);el('dm').textContent=result.length+' fiş Excel’e aktarıldı.';return}
    if(n>1&&!result.total)return request(1);
    active=result;view=result.rows;page=0;draw();
    const start=(n-1)*60;
    el('dn').textContent=(result.total?start+1:0)+'–'+(start+view.length)+' / '+result.total+' fiş';
    el('dm').textContent=result.total+' fiş bulundu. Excel tüm filtrelenmiş fişleri ve kalemlerini içerir.'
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
