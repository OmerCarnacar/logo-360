'use strict';
const $ = selector => document.querySelector(selector);
const lines = $('#lines');
for(let i=0;i<42;i++){
  const line=document.createElementNS('http://www.w3.org/2000/svg','path');
  const t=i/41;
  line.setAttribute('d',[
    'M-50',135+360*t,
    'C180',95+485*t, 246,530-135*t, 585,480+220*t,
    'S920',545+105*t, 1090,438+60*t,
    'S1320',125+430*t, 1570,150+162*t
  ].join(' '));
  lines.appendChild(line);
}
const reports=[
 {
  name:'Stok ve LOT',
  head:['Malzeme kodu','LOT numarası','Kapanış','Açılış','Fark','Sonuç'],
  rows:[
   ['DEMO-M01','LOT-A01',1250,1250,0,'Eşleşti'],
   ['DEMO-M02','LOT-B04',860,850,-10,'Fark var'],
   ['DEMO-M03','LOT-C02',480,480,0,'Eşleşti'],
   ['DEMO-M02','LOT-B05',140,150,10,'Fark var']
  ], note:'DEMO-M02 toplamı iki dönemde de 1.000 adet. İki LOT arasındaki 10 adetlik farkı inceleyin.'
 },{
  name:'Ambar yetkileri',
  head:['Hesap','Ambar','Genel izin','Giriş','Çıkış','Sonuç'],
  rows:[
   ['DEMO-Grup A','DEMO-01','Açık','Açık','Açık','Uyumlu'],
   ['DEMO-K01','DEMO-01','Kapalı','Açık','Kapalı','İncele'],
   ['DEMO-K02','DEMO-02','Açık','Kapalı','Açık','Tek yön'],
   ['DEMO-Grup B','DEMO-02','Kapalı','Kapalı','Kapalı','Uyumlu']
  ],note:'Tek yönlü izin göreve uygun olabilir. Genel ambar iznini ve grup üyeliğini birlikte kontrol edin.'
 }
];

// Tamamı kurgusal ürünler, fişler ve dönemler.
const types=['Talepler','Satınalma siparişleri','Satış siparişleri','Faturalar','Faturalanmamış irsaliyeler','Stok fişleri'];
const products={
  1:['Karton kutu','A01'],2:['Kapak','B04'],3:['Etiket','C02'],
  4:['Cam şişe','D01'],5:['Ayırıcı','E02'],6:['Koli bandı','F03']
};
// Kalem dizisi ürün, miktar, karşılanan, iptal ve birim fiyat bilgilerini taşır.
const records=[
 [0,'T01',21,'Paketleme','01',[[1,240,240],[2,180,140,10]],['A01']],
 [0,'T02',24,'Üretim','02',[[4,100,0],[3,200,0]]],
 [0,'T03',25,'Sevkiyat','01',[[5,80,80],[6,20,20]],['A02']],
 [1,'A01',22,'Satınalma','01',[[1,240,240,0,8],[2,170,140,0,2]],['T01','I01'],'C01'],
 [1,'A02',26,'Satınalma','01',[[5,80,80,0,4],[6,20,20,0,32]],['T03','F01'],'C02'],
 [1,'A03',29,'Satınalma','02',[[3,500,0,0,1.5],[4,200,0,0,12]],[],'C03'],
 [2,'S01',23,'Satış','01',[[1,200,180,0,10],[2,100,90,0,3]],['I02'],'C04'],
 [2,'S02',24,'Satış','02',[[3,120,120,0,2],[4,80,80,0,15]],['F02'],'C05'],
 [2,'S03',28,'Satış','01',[[5,60,60,0,6],[6,40,40,0,38]],['I03'],'C06'],
 [3,'F01',27,'Alış faturası','01',[[5,80,0,0,4],[6,20,0,0,32]],['A02'],'C02'],
 [3,'F02',26,'Satış faturası','02',[[3,120,0,0,2],[4,80,0,0,15]],['S02'],'C05'],
 [3,'F03',30,'Satış faturası','01',[[1,48,0,0,10],[2,96,0,0,3]],[],'C07'],
 [4,'I01',24,'Alış irsaliyesi','01',[[1,240,0,0,8],[2,140,0,0,2]],['A01'],'C01'],
 [4,'I02',25,'Satış irsaliyesi','01',[[1,180,0,0,10],[2,90,0,0,3]],['S01'],'C04'],
 [4,'I03',29,'Satış irsaliyesi','01',[[5,60,0,0,6],[6,40,0,0,38]],['S03'],'C06'],
 [5,'ST01',27,'Ambar transferi','01 → 02',[[1,75],[2,150]]],
 [5,'ST02',28,'Sarf fişi','02',[[3,45],[4,45]]],
 [5,'ST03',31,'Sayım fazlası','01',[[5,12],[6,6]]]
].map(([kind,id,day,type,wh,items,links=[],account])=>{
 const lines=items.map(([product,qty,done=0,cancel=0,price=0])=>{
  const [name,lot]=products[product];
  return {code:'DEMO-M0'+product,name,lot:'LOT-'+lot,qty,done,cancel,left:qty-done-cancel,price,net:qty*price}
 });
 const sum=k=>lines.reduce((n,line)=>n+line[k],0);
 const left=sum('left'),done=sum('done');
 const status=kind<3?(left?(done?'Kısmi':'Açık'):'Tamamlandı'):['Kayıtlı','Faturasız','Kayıtlı'][kind-3];
 return {id,no:'DEMO-'+id,kind,day:day+' Aralık',type,wh,lines,links,client:account?'DEMO-'+account:'',status,qty:sum('qty'),done,left,net:sum('net')}
});
const fmt=n=>typeof n==='number'?n.toLocaleString('tr-TR',{maximumFractionDigits:2}):n;
const money=n=>n.toLocaleString('tr-TR',{style:'currency',currency:'TRY'});
const norm=v=>v.toLocaleLowerCase('tr').replaceAll('ı','i');
const mainTable=$('.tablewrap table'),modal=$('#receipt');
const tabs=[...document.querySelectorAll('.tabs button')];
let selected=0,kind=0,list=[],active=null,queue=[],financeIndex=0;
const demoAccounts=[
 ['DEMO-K01','Merkez kasa',12000],['DEMO-K02','Şube kasası',3600],
 ['DEMO-B01','Vadesiz hesap',28000],['DEMO-B02','Tahsilat hesabı',9500]
];
const demoEntries=[
 ['DEMO-KF01','21 Aralık','Tahsilat',[[0,3200,'DEMO-C04']]],
 ['DEMO-KF02','22 Aralık','Ödeme',[[1,-640,'DEMO-C02']]],
 ['DEMO-BF01','23 Aralık','Gelen havale',[[2,7500,'DEMO-C04']]],
 ['DEMO-BF02','24 Aralık','Tahsilat',[[3,4800,'DEMO-C05']]],
 ['DEMO-KF03','25 Aralık','Bankaya yatırılan',[[0,-5000,'DEMO-B01'],[2,5000,'DEMO-K01']]],
 ['DEMO-KF04','26 Aralık','Kasalar arası aktarım',[[0,-1200,'DEMO-K02'],[1,1200,'DEMO-K01']]],
 ['DEMO-BF03','27 Aralık','Virman',[[2,-3000,'DEMO-B02'],[3,3000,'DEMO-B01']]],
 ['DEMO-KF05','28 Aralık','Ödeme',[[1,-250,'DEMO-C03']]],
 ['DEMO-BF04','29 Aralık','Gönderilen havale',[[3,-850,'DEMO-C02']]]
];
const statementHeaders=['Fiş no','Tarih','İşlem','Borç (TL)','Alacak (TL)','Bakiye (TL)'];
const entryHeaders=['Hesap','Karşı hesap','Borç (TL)','Alacak (TL)'];
function moneyReport(name,start){
 const accounts=demoAccounts.slice(start,start+2).map(([code,title,opening],i)=>{
  let balance=opening,debit=0,credit=0;
  const entries=[];
  for(const [no,day,type,parts] of demoEntries){
   const hit=parts.find(row=>row[0]===start+i);
   if(!hit)continue;
   const delta=hit[1],dr=Math.max(delta,0),cr=Math.max(-delta,0);
   debit+=dr;credit+=cr;balance+=delta;
   const lines=parts.map(([j,sum,other])=>[demoAccounts[j][0],other,Math.max(sum,0),Math.max(-sum,0)]);
   entries.push({row:[no,day,type,dr,cr,balance],lines})
  }
  return {row:[code,title,opening,debit,credit,balance],entries}
 });
 return {name,accounts,head:['Hesap kodu','Açıklama','Önceki (TL)','Borç (TL)','Alacak (TL)','Bakiye (TL)'],
  rows:accounts.map(a=>a.row),note:'Hesabı seçin. Ekstrede bir fişe tıklayarak tüm satırlarını inceleyin.'}
}
function statement(account){
 $('#statement').classList.remove('stock-mode');
 $('#statement small').textContent='DEMO A · Hesap hareketleri';
 $('#lotButtons').replaceChildren();
 const dialog=$('#statement'),entries=account.entries;
 $('#accountName').textContent=account.row[0]+' · '+account.row[1];
 $('#summary').textContent='Önceki bakiye '+money(account.row[2])+' · Son bakiye '+money(account.row[5]);
 fill($('#activity'),statementHeaders,entries.map(e=>e.row),'lines');
 const rows=[...$('#activity tbody').rows];
 function choose(i){
  const {row,lines}=entries[i];
  rows.forEach((tr,j)=>tr.querySelector('button').setAttribute('aria-pressed',String(i===j)));
  $('#receiptName').textContent=row[0]+' · '+row[2]+' · '+row[1];
  fill($('#entries'),entryHeaders,lines,'lines');
  $('#explanation').textContent='Hareket sonrası hesap bakiyesi '+money(row[5]);
  $('#place').textContent=(i+1)+' / '+entries.length;
  $('#earlier').disabled=!i;$('#later').disabled=i===entries.length-1;
  $('#earlier').onclick=()=>choose(i-1);$('#later').onclick=()=>choose(i+1);
  $('#toExcel').onclick=()=>excelFile(row[0],[['Hareket',['Hesap',...statementHeaders],[[account.row[0],...row]]],['Fiş satırları',entryHeaders,lines]])
 }
 rows.forEach((tr,i)=>linkRow(tr,()=>choose(i)));
 choose(0);dialog.showModal();dialog.scrollTop=0
}
function linkRow(tr,fn){
 const cell=tr.cells[0],b=document.createElement('button');
 b.textContent=cell.textContent;cell.replaceChildren(b);
 tr.classList.add('docrow');tr.onclick=fn
}
$('#exitStatement').onclick=()=>$('#statement').close();
const finance=[
 moneyReport('Kasa bakiyeleri',0),moneyReport('Banka bakiyeleri',2),
 {name:'Cari bakiyeler',head:['Cari kodu','Dönem','Borç (TL)','Alacak (TL)','Bakiye (TL)','Yön'],
 rows:[['DEMO-C01','DEMO A',4000,5200,-1200,'Alacak'],['DEMO-C02','DEMO A',960,960,0,'Dengede'],['DEMO-C04','DEMO A',7500,3000,4500,'Borç']],
 note:'Bakiye, borç toplamından alacak toplamı çıkarılarak hesaplanır.'},
 {name:'Çekler',head:['Portföy','Tür','Cari','Vade','Tutar (TL)','Durum'],
 rows:[['DEMO-Ç01','Müşteri çeki','DEMO-C04','22 Aralık',3000,'Tahsil edildi'],['DEMO-Ç02','Kendi çekimiz','DEMO-C01','31 Aralık',1200,'Kendi çekimiz']],
 note:'Yerel panelde çeki seçerek ilgili bordro hareketlerini görebilirsiniz.'},
 {name:'Senetler',head:['Portföy','Tür','Cari','Vade','Tutar (TL)','Durum'],
 rows:[['DEMO-SN1','Müşteri senedi','DEMO-C05','26 Aralık',900,'Portföyde'],['DEMO-SN2','Borç senedi','DEMO-C03','30 Aralık',2400,'Borç senedimiz']],
 note:'Vade ve güncel durumu birlikte kontrol edin.'},
 {name:'Hesap planı',head:['Kod','Hesap','Borç (TL)','Alacak (TL)','Bakiye (TL)','Durum'],
 rows:[['100','Kasa',0,0,0,'Aktif'],['100.01','Merkez kasa',8000,2500,5500,'Aktif'],['100.02','Şube kasası',0,0,0,'Pasif']],
 note:'Örnek hesaplar doğrudan kayıtları gösterir. Üst hesaplarda alt hesap tutarları toplanmaz.'},
 {name:'Hizmet kartları',head:['Kod','Hizmet','Tür','Birim','KDV (%)','Durum'],
 rows:[['DEMO-H01','Bakım','Alınan','Saat',20,'Aktif'],['DEMO-H02','Kurulum','Verilen','Adet',20,'Aktif'],['DEMO-H03','Nakliye','Alınan','Sefer',20,'Pasif']],
 note:'Yerel panelde bir hizmet kartı seçerek hareketlerine ve bağlı faturalarına geçebilirsiniz.'}
];
finance.forEach((report,i)=>{
 const b=document.createElement('button');b.textContent=report.name;
 b.onclick=()=>{financeIndex=i;render(3)};$('#financeKinds').append(b)
});
const kinds=$('#kinds');
types.forEach((name,i)=>{
 const btn=document.createElement('button');
 btn.textContent=name;
 btn.onclick=()=>{kind=i;$('#find').value='';render(0)};
 kinds.append(btn);
});
function headers(k){
 if(k<3)return ['Fiş no',k?'Cari':'Birim','Miktar',k===2?'Sevk':'Karşılanan','Kalan','Durum'];
 return ['Fiş no','Tür','Tarih','Ambar',k===5?'Adet':'Net tutar','Durum']
}
function values(d){
 if(d.kind<3)return [d.no,d.client||d.type,d.qty,d.done,d.left,d.status];
 return [d.no,d.type,d.day,d.wh,d.kind===5?d.qty:money(d.net),d.status]
}
function fill(table,head,rows,mode){
 const top=table.tHead,body=table.tBodies[0];
 top.replaceChildren();body.replaceChildren();
 const row=top.insertRow();
 for(const h of head){
  const th=document.createElement('th');th.textContent=h;th.scope='col';row.append(th)
 }
 rows.forEach((values,i)=>{
  const tr=body.insertRow();
  if(mode==='docs'){
   tr.className='docrow';tr.onclick=()=>openDoc(list[i],list);
  }
  values.forEach((v,j)=>{
   const cell=tr.insertCell();cell.dataset.label=head[j];
   if(mode==='docs'&&j===0){
    const b=document.createElement('button');b.textContent=v;b.setAttribute('aria-label',v+' fişini aç');
    b.setAttribute('aria-haspopup','dialog');cell.append(b);
   }else if(mode!=='lines'&&j===values.length-1){
    const pill=document.createElement('span');
    pill.className=mode==='finance'?'neutral':['Eşleşti','Tamamlandı','Uyumlu','Kayıtlı'].includes(v)?'good':'warn';
    pill.textContent=v;cell.append(pill);
   }else{
    cell.textContent=fmt(v);
    if(mode==='lot'&&j===4&&v){cell.className='diff';if(v>0)cell.textContent='+'+v}
    if(mode==='docs'&&kind<3&&j===4&&v)cell.className='diff'
   }
  })
 })
}
function render(i){
 selected=i;
 $('#demoAudit').hidden=i!==6;
 $('.tablewrap').hidden=$('.note').hidden=$('#excel').hidden=i===6;
 tabs.forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
 $('#belgeler').hidden=i!==0;
 $('#finance').hidden=i!==3;
 $('#stock').hidden=i!==1;
 $('#production').hidden=i!==4;
 $('#traceDemo').hidden=i!==5;
 [...$('#financeKinds').children].forEach((b,n)=>b.setAttribute('aria-pressed',String(n===financeIndex)));
 $('.tablewrap').scrollLeft=0;
 $('#excel').disabled=false;
 if(i===6)return;
 if(i===5)return renderTrace();
 if(i===4)return renderProduction();
 if(i===1&&showStock())return;
 if(i){
  const d=i===3?finance[financeIndex]:reports[i-1];
  fill(mainTable,d.head,d.rows,i===1?'lot':i===3?'finance':'auth');
  if(d.accounts)[...mainTable.tBodies[0].rows].forEach((tr,j)=>linkRow(tr,()=>statement(d.accounts[j])));
  $('.note').textContent=d.note;return
 }
 [...kinds.children].forEach((btn,j)=>btn.setAttribute('aria-pressed',String(j===kind)));
 const q=norm($('#find').value.trim());
 list=records.filter(d=>d.kind===kind&&(!q||norm([d.no,d.type,d.client,d.status,d.wh,...d.lines.flatMap(l=>[l.name,l.code,l.lot])].join(' ')).includes(q)));
 fill(mainTable,headers(kind),list.map(values),'docs');
 $('#count').textContent=list.length+' fiş';
 $('#excel').disabled=!list.length;
 $('.note').textContent=list.length?'Satırları görmek için bir fiş seçin. '+(kind===0?'Kalan miktar hesaplanırken iptaller de düşülür.':kind===4?'Bu irsaliyelerin fatura bağlantısı yok.':''):'Eşleşen fiş bulunamadı. Arama alanını temizleyin.'
}
function lineData(d,asExcel=false){
 const head=['Malzeme','Açıklama','LOT','Adet'];
 if(d.kind<3)head.push(d.kind===2?'Sevk':'Karşılanan',...(d.kind===0?['İptal']:[]),'Kalan');
 if(d.kind>0&&d.kind<5)head.push('Birim fiyat (TL)','Net (TL)');
 const rows=d.lines.map(l=>{
  const r=[l.code,l.name,l.lot,l.qty];
  if(d.kind<3)r.push(l.done,...(d.kind===0?[l.cancel]:[]),l.left);
  if(d.kind>0&&d.kind<5)r.push(...(asExcel?[l.price,l.net]:[money(l.price),money(l.net)]));
  return r
 });
 return {head,rows}
}
function openDoc(d,group){
 active=d;queue=group;
 const index=group.indexOf(d);
 $('#type').textContent=types[d.kind]+' · DEMO A';
 $('#number').textContent=d.no;
 const meta=$('#meta');meta.replaceChildren();
 const info=[['Tarih',d.day],[d.kind?'İşlem':'Birim',d.type],['Ambar',d.wh],['Durum',d.status]];
 if(d.client)info.push(['Cari',d.client]);
 for(const [key,value] of info){
  const pair=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd');
  dt.textContent=key;dd.textContent=value;pair.append(dt,dd);meta.append(pair)
 }
 const data=lineData(d);
 fill($('#receipt table'),data.head,data.rows,'lines');
 const sums=['Toplam '+fmt(d.qty)+' adet'];
 if(d.kind<3)sums.push('Kalan '+fmt(d.left)+' adet');
 if(d.kind>0&&d.kind<5)sums.push('Net '+money(d.net));
 $('#total').textContent=sums.join('   ·   ');
 const rel=$('#related');rel.replaceChildren();
 if(d.links.length)rel.append('Bağlı belgeler ');
 for(const id of d.links){
  const link=records.find(r=>r.id===id);
  const btn=document.createElement('button');btn.textContent=link.no+' ↗';
  btn.title=types[link.kind];
  btn.onclick=()=>openDoc(link,records.filter(x=>x.kind===link.kind));rel.append(btn)
 }
 $('#tip').textContent=[
  'Talep miktarından karşılanan ve iptal edilen adetler düşülür.',
  'Kalan miktarı teslim alma kayıtlarıyla karşılaştırın.',
  'Kalan miktarı sevk kayıtlarıyla karşılaştırın.',
  'Fatura miktarını ve net tutarı kaynak belgelerle karşılaştırın.',
  'Fatura bağlantısı yok. İrsaliye numarasıyla ilgili alış veya satış faturasını kontrol edin.',
  'Malzeme, ambar ve LOT bilgilerini stok hareketleriyle karşılaştırın.'
 ][d.kind];
 $('#pos').textContent=(index+1)+' / '+group.length;
 $('#prev').disabled=index===0;$('#nextDoc').disabled=index===group.length-1;
 if(!modal.open)modal.showModal();
 modal.scrollTop=0;$('#receipt .tablewrap').scrollLeft=0
}
function exportDocs(docs){
 const head=['Fiş no','Dönem','Tarih','Belge türü','İşlem / birim','Cari','Ambar','Durum','Toplam adet','Karşılanan / sevk','İptal','Kalan','Net (TL)','Bağlı belgeler'];
 const rows=docs.map(d=>[d.no,'DEMO A',d.day,types[d.kind],d.type,d.client,d.wh,d.status,d.qty,
  d.kind<3?d.done:null,d.kind===0?d.qty-d.done-d.left:null,d.kind<3?d.left:null,
  d.kind>0&&d.kind<5?d.net:null,d.links.map(id=>'DEMO-'+id).join(', ')]);
 const detail=docs.flatMap(d=>lineData(d,true).rows.map((r,i)=>[d.no,i+1,...r]));
 excelFile('LOGO-360-'+(docs.length===1?docs[0].no:types[docs[0].kind]),
  [['Fişler',head,rows],['Fiş satırları',['Fiş no','Sıra',...lineData(docs[0]).head],detail]])
}
$('#close').onclick=()=>modal.close();
$('#prev').onclick=()=>openDoc(queue[queue.indexOf(active)-1],queue);
$('#nextDoc').onclick=()=>openDoc(queue[queue.indexOf(active)+1],queue);
$('#single').onclick=()=>exportDocs([active]);
$('#find').oninput=()=>render(0);
tabs.forEach((tab,i)=>tab.addEventListener('click',()=>render(i)));
$('#excel').addEventListener('click',()=>{
 if(selected===5&&carryMode)return carryExcel(traceList);
 if(selected===5)return traceExcel(traceList.flatMap(x=>x.sales));
 if(selected===4)return prodExcel(prodList);
 if(!selected)return exportDocs(list);
 if(selected===1&&stockMode<2)return stockExcel();
 const d=selected===3?finance[financeIndex]:reports[selected-1];
 const sheets=[[d.name,d.head,d.rows]];
 if(d.accounts)sheets.push(['Hareketler',['Hesap',...statementHeaders],d.accounts.flatMap(a=>a.entries.map(e=>[a.row[0],...e.row]))]);
 excelFile('LOGO-360-DEMO-'+d.name,sheets)
});

// Örnek hareketler ana birimde saklanır. Ambar transferinin iki yönü aynı fişe bağlıdır.
const moves=[
 ['D01','20 Aralık','Devir',[[1,'01','A01',1190],[2,'01','B04',960],[2,'01','B05',140],[3,'02','C02',525]]],
 ['I01','24 Aralık','Alış irsaliyesi',[[1,'01','A01',240],[2,'01','B04',140]]],
 ['I02','25 Aralık','Satış irsaliyesi',[[1,'01','A01',-180],[2,'01','B04',-90]]],
 ['ST01','27 Aralık','Ambar transferi',[[1,'01','A01',-75],[1,'02','A01',75],[2,'01','B04',-150],[2,'02','B04',150]]],
 ['ST02','28 Aralık','Sarf fişi',[[3,'02','C02',-45],[4,'02','D01',-45]]],
 ['ST03','31 Aralık','Sayım fazlası',[[5,'01','E02',12],[6,'01','F03',6]]]
];
const inventoryHeads=['Malzeme','Ambar','LOT','Giriş','Çıkış','Bakiye'];
const movementHeads=['Fiş no','Tarih','İşlem','Giriş','Çıkış','Bakiye'];
const voucherHeads=['Malzeme','Ambar','LOT','Giriş','Çıkış'];
const stockViews=[...document.querySelectorAll('#stockKinds button')];
let stockMode=0,stockRows=[];
function stockGroups(separate){
 const groups=new Map();
 for(const [id,day,type,parts] of moves){
  for(const [n,w,l,q] of parts){
   const key=[n,w,separate?l:''].join('/');
   if(!groups.has(key))groups.set(key,{n,w,lot:separate?l:'',qty:0,plus:0,minus:0,events:[],lots:new Set()});
   const a=groups.get(key);
   a.lots.add(l);a.qty+=q;a.plus+=Math.max(q,0);a.minus+=Math.max(-q,0);
   const row=['DEMO-'+id,day,type,Math.max(q,0),Math.max(-q,0),a.qty];
   const lines=parts.map(([m,wh,lot,amt])=>['DEMO-M0'+m,wh,'LOT-'+lot,Math.max(amt,0),Math.max(-amt,0)]);
   a.events.push({row,lines})
  }
 }
 return [...groups.values()].map(a=>({...a,row:['DEMO-M0'+a.n,a.w,a.lot?'LOT-'+a.lot:a.lots.size+' LOT',a.plus,a.minus,a.qty]}))
}
const stocks=[stockGroups(false),stockGroups(true)];
function showStock(){
 stockViews.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===stockMode)));
 $('#stockControls').hidden=stockMode===2;
 if(stockMode===2)return false;
 const q=norm($('#material').value.trim()),w=$('#warehouse').value;
 stockRows=stocks[stockMode].filter(a=>(!w||a.w===w)&&norm([a.row[0],products[a.n][0],...[...a.lots].map(l=>'LOT-'+l)].join(' ')).includes(q));
 fill(mainTable,inventoryHeads,stockRows.map(a=>a.row),'lines');
 [...mainTable.tBodies[0].rows].forEach((tr,i)=>linkRow(tr,()=>showMoves(stockRows[i])));
 $('#excel').disabled=!stockRows.length;
 $('.note').textContent=stockRows.length?'Miktarlar adet cinsindedir. Malzeme kodunu seçerek LOT hareketlerini ve kaynak fişleri inceleyin.':'Eşleşen kayıt bulunamadı.';
 return true
}
function showMoves(a){
 const dlg=$('#statement'),entries=a.events;
 dlg.classList.add('stock-mode');
 $('#statement small').textContent='DEMO A · Malzeme hareketleri';
 $('#accountName').textContent=a.row[0]+' · '+products[a.n][0]+' · Ambar '+a.w;
 $('#summary').textContent='Giriş '+a.plus+' · Çıkış '+a.minus+' · Bakiye '+a.qty+' adet';
 const controls=$('#lotButtons');controls.replaceChildren();
 for(const set of stocks){
  for(const group of set.filter(x=>x.n===a.n&&x.w===a.w)){
   const btn=document.createElement('button');
   btn.textContent=group.lot?'LOT-'+group.lot+' · '+group.qty:'Tüm LOT’lar';
   btn.setAttribute('aria-pressed',String(group===a));btn.onclick=()=>showMoves(group);controls.append(btn)
  }
 }
 fill($('#activity'),movementHeads,entries.map(e=>e.row),'lines');
 const rows=[...$('#activity tbody').rows];
 function choose(i){
  const {row,lines}=entries[i];
  rows.forEach((tr,j)=>tr.querySelector('button').setAttribute('aria-pressed',String(i===j)));
  $('#receiptName').textContent=row[0]+' · '+row[2]+' · '+row[1];
  fill($('#entries'),voucherHeads,lines,'lines');
  lines.forEach((line,j)=>$('#entries tbody').rows[j].classList.toggle('selected',line[0]===a.row[0]&&line[1]===a.w&&(!a.lot||line[2]===a.row[2])));
  $('#explanation').textContent='Hareket sonrası bakiye '+row[5]+' adet';
  $('#place').textContent=(i+1)+' / '+entries.length;
  $('#earlier').disabled=i===0;$('#later').disabled=i===entries.length-1;
  $('#earlier').onclick=()=>choose(i-1);$('#later').onclick=()=>choose(i+1);
  $('#toExcel').onclick=()=>excelFile(row[0],[['Hareket',[...inventoryHeads.slice(0,3),...movementHeads],[[...a.row.slice(0,3),...row]]],['Fiş satırları',voucherHeads,lines]])
 }
 rows.forEach((tr,i)=>linkRow(tr,()=>choose(i)));
 choose(entries.length-1);if(!dlg.open)dlg.showModal();dlg.scrollTop=0
}
function stockExcel(){
 excelFile('LOGO-360-DEMO-Stok',[['Bakiyeler',inventoryHeads,stockRows.map(a=>a.row)],['Hareketler',[...inventoryHeads.slice(0,3),...movementHeads],stockRows.flatMap(a=>a.events.map(e=>[...a.row.slice(0,3),...e.row]))]])
}
stockViews.forEach((b,i)=>b.onclick=()=>{stockMode=i;render(1)});
$('#warehouse').onchange=$('#material').oninput=()=>render(1);

// Tamamı örnek kayıtlar. Aynı emirdeki giriş ve çıkışlar fiş referansıyla gösterilir.
const prodTabs=[...document.querySelectorAll('#prodKinds button')];
const orderHead=['Emir no','Tarih','Mamul','Plan (kg)','Üretilen (kg)','Fiş sayısı'];
const slipHead=['Fiş no','Tür','Emir no','Tarih','Ambar','Miktar (kg)'];
const splitHead=['Malzeme','Açıklama','Ambar','LOT','Miktar (kg)'];
function exampleOrder(id,day,wh,plan,output,raw,loss,quick=false){
 const no='DEMO-'+(quick?'HP':'UE')+id,date=day+' Aralık',item='M-'+id;
 const slips=[];
 function slip(type,prefix,lines){
  const number='DEMO-'+prefix+id;
  const row=[number,prodTabs[type].textContent,no,date,wh,lines.reduce((s,l)=>s+l[4],0)];
  slips.push({row,lines,type})
 }
 const inputs=(a,b)=>[['H-01','Buğday unu',wh,'LOT-U'+id,a],['H-01','Buğday unu',wh,'LOT-U'+(Number(id)+1),b]];
 slip(3,'SF',inputs(raw-20,20));
 slip(4,'FR',inputs(loss-1,1));
 slip(2,'UG',[[item,'Un karışımı',wh,'LOT-M'+id+'A',output-15],[item,'Un karışımı',wh,'LOT-M'+id+'B',15]]);
 return {row:[no,date,item,plan,output,slips.length],quick,slips}
}
const prodOrders=[exampleOrder('11',26,'01',100,98,98,2),exampleOrder('12',27,'02',80,78,78,2),exampleOrder('13',29,'01',null,60,60,3,true)];
let prodMode=0,prodList=[];
function renderProduction(){
 prodTabs.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===prodMode)));
 const q=norm($('#prodSearch').value.trim()),wh=$('#prodWh').value;
 prodList=[];
 for(const o of prodOrders){
  if(prodMode<2&&o.quick!==(prodMode===1))continue;
  const matches=o.slips.filter(s=>(prodMode<2||s.type===prodMode)&&(!wh||wh===s.row[4])&&
    norm([...o.row,...s.row,...s.lines.flat()].join(' ')).includes(q));
  if(prodMode<2&&matches.length)prodList.push({o,s:matches[0]});
  if(prodMode>=2)for(const s of matches)prodList.push({o,s})
 }
 fill(mainTable,prodMode<2?orderHead:slipHead,prodList.map(x=>prodMode<2?x.o.row:x.s.row),'lines');
 [...mainTable.tBodies[0].rows].forEach((tr,i)=>linkRow(tr,()=>productionDetail(prodList[i])));
 $('#excel').disabled=!prodList.length;
 $('.note').textContent=prodList.length?'Numarayı seçin. Emre bağlı fişleri ve her fişin LOT dağılımını inceleyin.':'Eşleşen kayıt bulunamadı.'
}
function prodExcel(records,one=false){
 const orders=[...new Set(records.map(x=>x.o))];
 const slips=records.flatMap(x=>one||prodMode>=2?[x.s]:x.o.slips);
 excelFile('LOGO-360-DEMO-Uretim',[['Emirler',orderHead,orders.map(o=>o.row)],['Fişler',slipHead,slips.map(s=>s.row)],
  ['LOT dağılımı',['Emir no','Fiş no','Tür',...splitHead],slips.flatMap(s=>s.lines.map(l=>[s.row[2],s.row[0],s.row[1],...l]))]])
}
function productionDetail({o,s}){
 const dlg=$('#statement');
 dlg.classList.add('stock-mode');
 $('#statement small').textContent='DEMO A · '+(o.quick?'Hızlı üretim':'Üretim emri');
 $('#accountName').textContent=o.row[0]+' · '+o.row[2]+' · '+o.row[1];
 $('#summary').textContent=(o.quick?'':'Plan '+o.row[3]+' kg · ')+'Gerçekleşen '+o.row[4]+' kg · '+o.slips.length+' bağlı fiş';
 const short=row=>[row[0],row[1],row[4],row[5]];
 fill($('#activity'),short(slipHead),o.slips.map(x=>short(x.row)),'lines');
 const rows=[...$('#activity tbody').rows];
 function choose(i,lot=''){
  const active=o.slips[i];
  rows.forEach((tr,j)=>tr.querySelector('button').setAttribute('aria-pressed',String(i===j)));
  $('#receiptName').textContent=active.row[0]+' · '+active.row[1]+' · LOT dağılımı';
  fill($('#entries'),splitHead,active.lines,'lines');
  active.lines.forEach((line,j)=>$('#entries tbody').rows[j].classList.toggle('selected',line[3]===lot));
  $('#explanation').textContent='Fiş toplamı '+active.row[5]+' kg · '+active.lines.length+' LOT satırı';
  $('#place').textContent=(i+1)+' / '+rows.length;
  $('#earlier').disabled=i===0;$('#later').disabled=i===rows.length-1;
  $('#earlier').onclick=()=>choose(i-1);$('#later').onclick=()=>choose(i+1);
  $('#toExcel').onclick=()=>prodExcel([{o,s:active}],true);
  const controls=$('#lotButtons');controls.replaceChildren();
  for(const code of new Set(o.slips.flatMap(x=>x.lines.map(l=>l[3])))){
   const b=document.createElement('button');
   b.textContent=code;b.setAttribute('aria-pressed',String(code===lot));
   b.onclick=()=>{
    const has=x=>x.lines.some(l=>l[3]===code);
    const next=o.slips.findIndex((x,j)=>j>i&&has(x));
    choose(has(active)&&code!==lot?i:next>=0?next:o.slips.findIndex(has),code)
   };
   controls.append(b)
  }
 }
 rows.forEach((tr,i)=>linkRow(tr,()=>choose(i)));
 const q=norm($('#prodSearch').value.trim());
 choose(o.slips.indexOf(s),q?s.lines.find(l=>norm(l[3]).includes(q))?.[3]:'');
 dlg.showModal();dlg.scrollTop=0
}
prodTabs.forEach((b,i)=>b.onclick=()=>{prodMode=i;render(4)});
$('#prodWh').onchange=$('#prodSearch').oninput=()=>render(4);

// Satışlar örnek üretim fişlerinin LOT'larına bağlı. Tüketim miktarları emir düzeyindedir.
const shipments=prodOrders.flatMap((order,i)=>{
 const [use,waste,receipt]=order.slips;
 const [a,b]=receipt.lines;
 function delivery(j,line,qty,billed=true){
  const id=String(i*3+j+1).padStart(2,'0');
  const customer=['DEMO Market','DEMO Gıda','DEMO Mağaza'][(j+i)%3];
  const invoice=billed?'DEMO-FT'+id:'Faturasız';
  const slip='DEMO-IR'+id;
  const date=(27+i*2)+' Aralık';
  return {order,use,waste,receipt,line,qty,customer,invoice,slip,date,
    row:[billed?invoice:slip,customer,line[3],order.row[0],qty,billed?'Faturalı':'Sevk']}
 }
 return [delivery(0,a,a[4]-10),delivery(1,a,10),delivery(2,b,b[4],i!==1)]
});
const traceDirections=[...document.querySelectorAll('#directions button')];
const rawHead=['Hammadde LOT’u','Malzeme','Emir','Mamul LOT’u','Müşteri','Fatura'];
const salesHead=['Fatura / irsaliye','Müşteri','Mamul LOT’u','Emir','kg','Durum'];
const pathHead=['Hareket','LOT','Malzeme','kg','Belge'];
let reverse=false,carryMode=false,traceList=[];
function renderTrace(){
 traceDirections.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===(carryMode?2:+reverse))));
 $('#traceSearch').placeholder=carryMode?'LOT, firma veya fiş':'LOT, emir, fatura veya müşteri';
 if(carryMode)return renderCarry();
 const q=norm($('#traceSearch').value.trim());
 traceList=[];
 const groups=new Map();
 for(const s of shipments){
  for(const input of s.use.lines){
   if(!norm([...input,...s.row,s.slip,s.line[0],s.line[1],s.use.row[0],s.receipt.row[0]].join(' ')).includes(q))continue;
   const key=reverse?s.slip:input[3];
   if(!groups.has(key))groups.set(key,{raw:reverse?'':input[3],sales:[]});
   const group=groups.get(key);
   if(!group.sales.includes(s))group.sales.push(s)
  }
 }
 for(const group of groups.values()){
  const {sales,raw}=group;
  const count=project=>new Set(sales.map(project)).size;
  group.row=reverse?sales[0].row:[raw,'H-01 · Buğday unu',count(s=>s.order),count(s=>s.line[3]),count(s=>s.customer),sales.filter(s=>s.invoice!=='Faturasız').length];
  traceList.push(group)
 }
 fill(mainTable,reverse?salesHead:rawHead,traceList.map(x=>x.row),'lines');
 [...mainTable.tBodies[0].rows].forEach((tr,i)=>linkRow(tr,()=>traceDialog(traceList[i])));
 $('#traceCount').textContent=traceList.length+' kayıt';
 $('#excel').disabled=!traceList.length;
 $('.note').textContent=reverse?'Fatura veya irsaliye numarasından mamul ve sarf LOT’larına geri gidin.':'Hammadde LOT’unu seçerek bağlı emirleri, mamul LOT’larını ve satışları açın.'
}
function traceRows(s){
 const rows=[];
 for(const slip of [s.use,s.waste,s.receipt]){
  for(const line of slip.lines){
   if(slip===s.receipt&&line!==s.line)continue;
   rows.push([slip.row[1],line[3],line[0]+' · '+line[1],line[4],slip.row[0]])
  }
 }
 rows.push([s.invoice==='Faturasız'?'Sevk':'Satış',s.line[3],s.line[0]+' · '+s.line[1],s.qty,s.row[0]]);
 return rows
}
function traceExcel(sales){
 const unique=[...new Set(sales)],orders=[...new Set(unique.map(s=>s.order))];
 excelFile('LOGO-360-DEMO-LOT-izi',[
  ['Satış ve sevk',[...salesHead,'Tarih','İrsaliye'],unique.map(s=>[...s.row,s.date,s.slip])],
  ['Emirler',orderHead,orders.map(o=>o.row)],
  ['Emir hareketleri',['Emir','Fiş','Tür',...splitHead],orders.flatMap(o=>o.slips.flatMap(s=>s.lines.map(l=>[o.row[0],s.row[0],s.row[1],...l])))]])
}
function traceDialog({sales,raw}){
 const dlg=$('#statement');dlg.classList.add('stock-mode','trace-mode');
 $('#statement small').textContent='DEMO A · '+(raw?'İleri izleme':'Geri izleme');
 $('#accountName').textContent=raw?'Buğday unu · '+raw:sales[0].row[0]+' · '+sales[0].customer;
 const buttons=$('#lotButtons');buttons.replaceChildren();
 const head=['Belge','Müşteri','Mamul LOT’u','kg'];
 fill($('#activity'),head,sales.map(s=>[s.row[0],s.customer,s.line[3],s.qty]),'lines');
 const rows=[...$('#activity tbody').rows];
 function choose(i){
  const s=sales[i];
  rows.forEach((row,j)=>row.querySelector('button').setAttribute('aria-pressed',String(i===j)));
  $('#summary').textContent=s.date+' · '+s.slip+' · '+s.invoice+' · '+s.customer+' · '+s.qty+' kg';
  $('#receiptName').textContent=s.order.row[0]+' · '+s.line[3]+' · Ambar '+s.line[2];
  const path=traceRows(s);
  fill($('#entries'),pathHead,path,'lines');
  path.forEach((line,j)=>$('#entries tbody').rows[j].classList.toggle('selected',line[1]===(raw||s.line[3])));
  buttons.replaceChildren();
  function action(title,fn){
   const b=document.createElement('button');b.textContent=title;b.onclick=fn;buttons.append(b)
  }
  if(raw)action('← '+s.row[0]+' ile geri izle',()=>traceDialog({sales:[s],raw:''}));
  else for(const l of s.use.lines)action(l[3]+' ile ileri izle →',()=>traceDialog({raw:l[3],sales:shipments.filter(x=>x.use.lines.some(r=>r[3]===l[3]))}));
  action('Üretim emrini aç',()=>productionDetail({o:s.order,s:s.receipt}));
  $('#explanation').textContent='Sarf ve fire miktarları emrin tamamına aittir. Mamul LOT’larına tüketim payı atanmaz.';
  $('#place').textContent=(i+1)+' / '+sales.length;
  $('#earlier').disabled=i===0;$('#later').disabled=i===sales.length-1;
  $('#earlier').onclick=()=>choose(i-1);$('#later').onclick=()=>choose(i+1);
  $('#toExcel').onclick=()=>traceExcel([s])
 }
 rows.forEach((r,i)=>linkRow(r,()=>choose(i)));choose(0);
 if(!dlg.open)dlg.showModal();dlg.scrollTop=0
}
$('#statement').addEventListener('close',()=>$('#statement').classList.remove('trace-mode'));
traceDirections.forEach((b,i)=>b.onclick=()=>{carryMode=i===2;reverse=i===1;$('#traceSearch').value='';render(5)});
$('#traceSearch').oninput=()=>render(5);

const carryHead=['Açılış LOT’u','Firma / dönem','Ambar','Kapanış (kg)','Açılış (kg)','Fark (kg)','Durum'];
const carryEvents=['Belge','Firma / dönem','İşlem','kg'];
const carryFields=['Tarih','Malzeme','LOT','Ambar','Açıklama'];
const carryExamples=[
 {row:['LOT-D41','DEMO A / 02','01',80,80,0,'Devir uyumlu'],events:[
  ['UG-41','DEMO A / 01','Üretimden giriş',80,'28 Aralık','M-41','LOT-D41','01','Üretim emri UE-41 · Dönem sonu 80 kg'],
  ['DV-41','DEMO A / 02','Devir girişi',80,'01 Ocak','M-41','LOT-D41','01','Aynı malzeme, LOT, ambar ve miktar'],
  ['IR-41','DEMO A / 02','Sevk',30,'04 Ocak','M-41','LOT-D41','01','DEMO B firmasına sevk'],
  ['AL-41','DEMO B / 01','Alış',30,'04 Ocak','M-41','LOT-D41','02','Transfer adayı · Sevk tarihi ve miktarı aynı'],
  ['FT-41','DEMO B / 01','Satış',18,'06 Ocak','M-41','LOT-D41','02','DEMO Market · Satış sonrası 12 kg']]},
 {row:['LOT-D52','DEMO B / 01','02',50,46,-4,'Devir farkı'],events:[
  ['UG-52','DEMO A / 01','Üretimden giriş',50,'29 Aralık','M-52','LOT-D52','02','Önceki firma kapanışı 50 kg'],
  ['DV-52','DEMO B / 01','Devir girişi',46,'01 Ocak','M-52','LOT-D52','02','Açılış 4 kg eksik. Fiş miktarını kontrol edin.']]},
 {row:['DEVİR','DEMO A / 02','01',60,60,0,'Devir adayı'],events:[
  ['UG-63','DEMO A / 01','Üretimden giriş',25,'27 Aralık','M-63','LOT-D63','01','Aday LOT · Kapanış 25 kg'],
  ['UG-64','DEMO A / 01','Üretimden giriş',35,'29 Aralık','M-63','LOT-D64','01','Aday LOT · Kapanış 35 kg'],
  ['DV-63','DEMO A / 02','Toplu devir',60,'01 Ocak','M-63','DEVİR','01','Malzeme toplamı uyumlu. Eski LOT dağılımı doğrulanamıyor.']]}
];
function renderCarry(){
 const q=norm($('#traceSearch').value.trim());
 traceList=carryExamples.filter(x=>norm([...x.row,...x.events.flat()].join(' ')).includes(q));
 fill(mainTable,carryHead,traceList.map(x=>x.row),'lines');
 [...mainTable.tBodies[0].rows].forEach((tr,i)=>{
  linkRow(tr,()=>carryDialog(traceList[i]));
  if(traceList[i].row[5])tr.cells[5].className='diff'
 });
 $('#traceCount').textContent=traceList.length+' kayıt';
 $('#excel').disabled=!traceList.length;
 $('.note').textContent='Açılış LOT’unu seçin. Önceki kapanışı, devir fişini ve sonraki hareketleri izleyin. Toplu devirde miktarlar malzeme toplamıdır.'
}
function carryExcel(list){
 excelFile('LOGO-360-DEMO-Devir-LOT',[['Devirler',carryHead,list.map(x=>x.row)],
  ['Belgeler',['Açılış LOT’u',...carryEvents,...carryFields],list.flatMap(x=>x.events.map(e=>[x.row[0],...e]))]])
}
function carryDialog(x){
 const dlg=$('#statement'),events=x.events;
 dlg.classList.add('stock-mode','carry-mode');
 $('#statement small').textContent='DEMO · Firma ve dönem devri';
 $('#accountName').textContent=x.row[0]+' · '+x.row[6];
 $('#summary').textContent='Kapanış '+x.row[3]+' kg · Açılış '+x.row[4]+' kg · Fark '+x.row[5]+' kg';
 fill($('#activity'),carryEvents,events.map(e=>e.slice(0,4)),'lines');
 const rows=[...$('#activity tbody').rows];
 const controls=$('#lotButtons');controls.replaceChildren();
 const opening=events.findIndex(e=>e[0].startsWith('DV-'));
 function choose(i){
  const e=events[i];
  rows.forEach((tr,j)=>tr.querySelector('button').setAttribute('aria-pressed',String(i===j)));
  $('#receiptName').textContent=e[0]+' · '+e[2]+' · '+e[3]+' kg';
  fill($('#entries'),carryFields,[e.slice(4)],'lines');
  $('#explanation').textContent=x.row[6]==='Devir adayı'?'LOT kodu değiştiği için eski LOT’lar yalnızca adaydır.':x.row[6]==='Devir farkı'?'Önceki kapanış ile yeni açılış arasında 4 kg fark var.':'İki firmanın sevk ve alış belgelerini karşılaştırın.';
  $('#place').textContent=(i+1)+' / '+rows.length;
  $('#earlier').disabled=i===0;$('#later').disabled=i===rows.length-1;
  $('#earlier').onclick=()=>choose(i-1);$('#later').onclick=()=>choose(i+1);
  $('#toExcel').onclick=()=>carryExcel([x])
 }
 for(const [i,title] of [[0,'← Önceki dönem'],[opening,'Devir fişi'],[events.length-1,'Son hareket →']]){
  if(title==='Son hareket →'&&opening===events.length-1)continue;
  const b=document.createElement('button');b.textContent=title;b.onclick=()=>choose(i);controls.append(b)
 }
 rows.forEach((tr,i)=>linkRow(tr,()=>choose(i)));choose(opening);
 $('#toExcel').textContent='Zinciri Excel’e aktar';dlg.showModal();dlg.scrollTop=0
}
$('#statement').addEventListener('close',()=>{
 $('#statement').classList.remove('carry-mode');$('#toExcel').textContent='Fişi Excel’e aktar'
});
// Tamamen kurgusal fişler. Demo hiçbir SQL veya panel adresine bağlanmaz.
const showAudit=LotAudit.mount($('#demoAudit'),'demo');
function scanDemo(){
 const lot=(code,lot,qty,doc,wh='01')=>['LOT',code,wh,lot,'kg',qty,doc];
 const before=[lot('M-63','LOT-D63',25),lot('M-63','LOT-D64',35),
  lot('M-41','LOT-D41',80),lot('M-72','LOT-K72',55),lot('M-85','SAYIM',32)];
 const after=[lot('M-63','DEVİR',60,'DV-63'),lot('M-41','LOT-D41',80,'DV-41'),
  lot('M-72','DEVİR',45,'DV-72'),lot('M-85','DEVİR',30,'DV-85')];
 const other=[lot('M-52','LOT-D52',50,null,'02'),lot('M-91','LOT-K91',75,null,'02')];
 const carried=[lot('M-52','LOT-D52',46,'DV-52','02'),lot('M-91','SAYIM',80,'DV-91','02')];
 showAudit([LotAudit.compare(before,after,'DEMO A / 01','DEMO A / 02'),
            LotAudit.compare(other,carried,'DEMO A / 01','DEMO B / 01')],new Date().toISOString());
}
$('#demoAudit [data-run]').onclick=scanDemo;
scanDemo();
setInterval(scanDemo,30*60*1000);
const requestedList=new URLSearchParams(location.search).get('liste');
carryMode=requestedList==='devirlot';
render(requestedList==='denetim'?6:carryMode||requestedList==='iz'?5:requestedList==='uretim'?4:requestedList==='stok'?1:0);
