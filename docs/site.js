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
  name:'Siparişler',
  head:['Sipariş no','Tür','Miktar','Karşılanan','Kalan','Sonuç'],
  rows:[
   ['DEMO-S01','Satış',300,270,30,'Açık'],
   ['DEMO-A02','Satınalma',240,240,0,'Tamamlandı'],
   ['DEMO-A03','Satınalma',500,320,180,'Açık'],
   ['DEMO-S04','Satış',200,200,0,'Tamamlandı']
  ],note:'Satışta sevk bekleyen 30 adet, satınalmada teslim alınacak 180 adet bulunuyor.'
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
let selected=0;
const tabs=[...document.querySelectorAll('.tabs button')];
function render(i){
 selected=i;
 tabs.forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
 const data=reports[i],head=$('thead'),body=$('tbody');
 head.replaceChildren();body.replaceChildren();
 const row=head.insertRow();
 for(const h of data.head){
  const th=document.createElement('th');th.textContent=h;th.scope='col';row.append(th)
 }
 for(const values of data.rows){
  const tr=body.insertRow();
  values.forEach((v,j)=>{
   const cell=tr.insertCell();cell.dataset.label=data.head[j];
   if(j===values.length-1){
    const pill=document.createElement('span');
    pill.className=['Eşleşti','Tamamlandı','Uyumlu'].includes(v)?'good':'warn';
    pill.textContent=v;cell.append(pill);
   }else{
    cell.textContent=typeof v==='number'?v.toLocaleString('tr-TR'):v;
    if(i===0&&j===4&&v){cell.className='diff';if(v>0)cell.textContent='+'+v}
   }
  })
 }
 $('.tablewrap').scrollLeft=0;
 $('.note').textContent=data.note;
}
tabs.forEach((tab,i)=>tab.addEventListener('click',()=>render(i)));
$('#excel').addEventListener('click',()=>{
 const d=reports[selected];
 excelFile('LOGO-360-DEMO-'+(selected+1),[[d.name,d.head,d.rows]])
});
render(0);
