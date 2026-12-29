/* LOGO 360 · Yerel dosyalar, örnekler ve salt okunur panel için ortak denetim görünümü. */
const LotAudit=(()=>{
 const rules={
  carry_both:['LOT izi yok ve miktar farklı','Eski etiketleri ve stok ekstresini devir fişiyle karşılaştırın.'],
  carry_base:['Ortak kod ve miktar farkı','Özgün kod doğrulanamıyor. Sayım ve tedarikçi etiketlerini araştırın.'],
  carry_lost:['Miktar eşit, LOT izi yok','Toplam eşit. Birleştirme ve yeniden etiketleme kayıtlarını doğrulayın.'],
  carry_lot:['Aynı LOT’ta miktar farkı','LOT bazında sayım, transfer, iade ve sevkleri inceleyin.'],
  carry_absent:['Açılış bulunamadı','Malzeme kodu değişikliğini ve açılış kayıtlarını kontrol edin.'],
  carry_alloc:['LOT dağıtımı tutmuyor','Stok satırıyla LOT dağıtımını ve ambarı karşılaştırın.'],
  carry_qty:['Stok miktarı farklı','Kapanış ve açılışta aynı ana birimi kullandığınızı doğrulayın.'],
  carry_check:['Eşleme belirsiz','Önceki malzemeyi ve ana birimini doğrulayın.']
 };
 const round=n=>Math.round(n*1e6)/1e6;
 const common=v=>/^(DEVI[RST]|SAYIM|IADE($| )|KARIŞIK ÜRÜN|MUHTELIF|LOT YOK|0+$|[-.]+$)/.test(v.trim().toUpperCase().replaceAll('İ','I'));
 function compare(before,after,source,target){
  const groups=new Map(),rows=[];
  for(const [side,data] of [before,after].entries()){
   for(const [kind,code,wh,lot,unit,qty,doc] of data){
    if(!['STOK','LOT'].includes(kind))continue;
    const key=JSON.stringify([code,unit]);
    if(!groups.has(key))groups.set(key,{code,unit,sides:[[],[]]});
    groups.get(key).sides[side].push({kind,wh,lot,qty,doc});
   }
  }
  const newCodes=new Set(after.filter(r=>['LOT','STOK'].includes(r[0])).map(r=>r[1]));
  for(const {code,unit,sides} of groups.values()){
   const [old,openingRows]=sides.map(s=>s.filter(x=>x.kind==='LOT'));
   if(!old.length&&!openingRows.length)continue;
   const [base,next]=[old,openingRows].map(items=>{
    const map=new Map();
    for(const x of items)map.set(x.lot,(map.get(x.lot)||0)+x.qty);
    return map;
   });
   const sum=list=>round(list.reduce((n,x)=>n+x.qty,0));
   const stock=sides.map(s=>s.filter(x=>x.kind==='STOK'));
   const [closing,opening]=sides.map((s,i)=>s.length?sum(stock[i].length?stock[i]:s):null);
   const delta=closing===null||opening===null?null:round(opening-closing);
   const originals=[...base.keys()].filter(l=>!common(l)&&round(base.get(l))>0);
   const absent=originals.filter(l=>round(next.get(l)||0)<=0);
   const changed=originals.filter(l=>!absent.includes(l)&&round(next.get(l)-base.get(l)))
    .map(l=>[l,round(base.get(l)),round(next.get(l)),round(next.get(l)-base.get(l))]);
   const flags=[];
   if(closing===null||opening===null&&newCodes.has(code))flags.push('carry_check');
   else if(opening===null&&originals.length)flags.push('carry_absent');
   else if(absent.length)flags.push(delta?'carry_both':'carry_lost');
   else if(delta)flags.push(!originals.length&&[...next.keys()].some(common)?'carry_base':'carry_qty');
   if(changed.length)flags.push('carry_lot');
   if(stock[1].length&&sum(openingRows)!==opening)flags.push('carry_alloc');
   if(!flags.length)continue;
   const lots=old.map(x=>[x.lot,x.wh,x.qty,null,absent.includes(x.lot)?'İz yok':common(x.lot)?'Ortak kod':changed.some(c=>c[0]===x.lot)?'Miktar farklı':'—']);
   const entries=openingRows.map(x=>[x.doc,null,x.wh,null,null,x.lot,x.qty,null,null,'']);
   rows.push({code,unit,oldunit:unit,closing,opening,delta,lots,entries,changed,rules:flags,
    stock_gap:stock[0].length>0&&sum(old)!==closing});
  }
  const docs=new Set(after.map(x=>x[6]).filter(Boolean));
  return {source,target,rows,checked:after.length,docs:docs.size||null,status:'Karşılaştırıldı'};
 }
 const fmt=v=>typeof v==='number'?v.toLocaleString('tr-TR',{maximumFractionDigits:6}):v??'—';
 const text=v=>String(fmt(v)).replace(/[&<>"]/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[x]));
 const norm=v=>v.toUpperCase().replaceAll('İ','I');
 const cols=a=>a.map(v=>'<td>'+text(v)+'</td>').join('');
 const table=(head,body)=>`<div class="la-scroll" tabindex="0"><table><thead><tr>${head.map(h=>'<th>'+text(h)+'</th>').join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
 const grid=(head,rows)=>table(head,rows.map(r=>'<tr>'+cols(r)+'</tr>').join(''));
 const oldHeaders=['Eski LOT','Ambar','Net','LOT ref.','Durum'];
 const newHeaders=['Fiş','Tarih','Ambar','Satır ref.','Satır miktarı','LOT','LOT miktarı','Hareket ref.','Tür','Dağıtım'];
 const diffHeaders=['LOT','Kapanış','Açılış','Fark'];
 const scopeHeaders=['Kaynak','Hedef','Fiş','Satır','Durum'];
 const label=r=>r.rules.map(k=>rules[k][0]).join(' · ');
 const action=r=>r.rules.map(k=>rules[k][1]).join(' ');
 function mount(root,mode){
  const local=mode==='local',demo=mode==='demo';
  const get=q=>root.querySelector(q);
  let all=[],filtered=[],page=0,scope=[],stamp='',unavailable=false;
  root.classList.add('la');
  root.innerHTML=`<div class="la-top"><div><h3>Otomatik LOT devir denetimi</h3>
   <div class="la-time" role="status">İlk tarama bekleniyor</div></div><div class="la-actions">
   ${demo?'<button data-run>Tekrar tara</button>':''}<button data-save disabled>Excel’e aktar</button></div></div>
   <div class="la-metrics"></div><div class="la-filter">
   <input type="search" placeholder="Malzeme, LOT veya fiş ara" aria-label="Devirde ara">
   <select aria-label="Devir bulgusu"><option value="">Tüm bulgular</option>${Object.entries(rules).map(([k,v])=>`<option value="${k}">${v[0]}</option>`).join('')}</select>
   <span data-count></span></div><div data-rows></div>
   <div class="la-pages"><button data-prev>Önceki</button><button data-next>Sonraki</button></div>
   <details class="la-scope"><summary>Tarama kapsamı ve hesaplama</summary><div data-scans></div>
   <p>Fark, tüm ambarlarda açılış eksi kapanıştır. Bir malzeme birden fazla kurala girebilir. LOT izinin bulunmaması fiziksel kaybı kanıtlamaz.
   ${local?'Bitişik dönemler tekil kart kimliği veya kart kodu ve aynı ana birimle karşılaştırılır.':'Malzeme kodu ve birim eşleştirilir. Stok toplamı yoksa LOT satırları toplanır.'}</p></details>
   <dialog aria-label="LOT ve fiş ayrıntıları"><div class="la-top"><h3></h3><button data-close>Kapat</button></div><div data-proof></div></dialog>`;
  const dialog=get('dialog'),select=get('select');
  get('[data-close]').onclick=()=>dialog.close();
  function inspect(r){
   get('dialog h3').textContent=r.code+' · '+r.source+' → '+r.target;
   get('[data-proof]').innerHTML=`<p>${text(r.title||'')} · ${text(r.unit)} · ${text(label(r))}</p>
    <p>${text(action(r))}</p>${r.stock_gap?'<p>Eski LOT neti stok kapanışından farklı.</p>':''}
    ${r.changed.length?grid(diffHeaders,r.changed):''}
    <h4>Kapanış · ${text(r.oldcode||r.code)} · ${text(r.closing)} ${text(r.oldunit)}</h4>
    ${r.lots.length?grid(oldHeaders,r.lots):'Eski LOT bulunamadı.'}
    <h4>Açılış · ${text(r.opening)} ${text(r.unit)}</h4>
    ${r.entries.length?grid(local?newHeaders:['Fiş','Ambar','LOT','LOT miktarı'],local?r.entries:r.entries.map(v=>[v[0],v[2],v[5],v[6]])):'Açılış LOT satırı bulunamadı.'}`;
   dialog.showModal();dialog.scrollTop=0;
  }

  function draw(){
   const q=norm(get('input').value.trim());
   filtered=all.filter(r=>(!select.value||r.rules.includes(select.value))&&(!q||r.search.includes(q)));
   const start=page*40;
   get('[data-count]').textContent=fmt(filtered.length)+' kayıt';
   get('[data-save]').disabled=unavailable||(!filtered.length&&!scope.length);
   get('.la-pages').hidden=filtered.length<=40;
   get('[data-prev]').disabled=!page;
   get('[data-next]').disabled=start+40>=filtered.length;
   get('.la-metrics').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(select.value===b.dataset.kind)));
   get('[data-rows]').innerHTML=filtered.length?table(['Malzeme','Bulgu','Kapanış','Açılış','Fark','Birim','Hedef'],
    filtered.slice(start,start+40).map((r,i)=>`<tr><td><button data-item="${i+start}">${text(r.code)} ↗</button></td><td>${text(label(r))}</td>${cols([r.closing,r.opening,r.delta,r.unit,r.target])}</tr>`).join('')):'<p>Bu seçimde gösterilecek kayıt yok.</p>';
  }
  get('[data-rows]').onclick=e=>{const b=e.target.closest('[data-item]');if(b)inspect(filtered[+b.dataset.item])};
  get('[data-prev]').onclick=()=>{page--;draw()};
  get('[data-next]').onclick=()=>{page++;draw()};
  get('input').oninput=select.onchange=()=>{page=0;draw()};
  get('.la-metrics').onclick=e=>{
   const b=e.target.closest('button');if(!b)return;
   select.value=select.value===b.dataset.kind?'':b.dataset.kind;select.onchange();
  };
  get('[data-save]').onclick=()=>{
   const id=r=>[r.source,r.target,r.code,r.unit];
   const head=['Kaynak','Hedef','Malzeme','Birim'];
   const lines=key=>filtered.flatMap(r=>r[key].map(v=>[...id(r),...v]));
   excelFile('LOGO-360-'+(demo?'DEMO-':'')+'LOT-denetimi',[
    ['Bulgular',[...head,'Bulgu','Kapanış','Açılış','Fark','Öneri','Tarama','Eski kod','Eski birim','Stok ve LOT neti farklı'],
     filtered.map(r=>[...id(r),label(r),r.closing,r.opening,r.delta,action(r),stamp,r.oldcode,r.oldunit,r.stock_gap?'Evet':''])],
    ['Eski LOT',[...head,...oldHeaders],lines('lots')],['Açılış',[...head,...newHeaders],lines('entries')],
    ['LOT farkı',[...head,...diffHeaders],lines('changed')],['Kapsam',scopeHeaders,scope]]);
  };
  function update(scans,time){
   stamp=time;
   all=scans.flatMap(s=>s.rows.map(r=>({...r,source:s.source,target:s.target,
    search:norm([r.code,r.oldcode,r.title,s.source,s.target,...r.lots.map(l=>l[0]),...r.entries.map(t=>[t[0],t[5]].join(' '))].join(' '))})));
   const rank=r=>Object.keys(rules).findIndex(k=>r.rules.includes(k));
   all.sort((a,b)=>rank(a)-rank(b));
   scope=scans.map(s=>[s.source||'—',s.target,s.docs,s.checked,s.status]);
   get('[data-scans]').innerHTML=grid(scopeHeaders,scope);
   const failed=scans.filter(s=>s.status==='Hata').length;
   const compared=scans.filter(s=>s.status==='Karşılaştırıldı').length;
   const status=get('.la-time');
   status.classList.toggle('la-warn',!!failed||!compared);
   status.textContent=(demo?'Kurgusal veri · 30 dk':local?'Otomatik · 30 dk':'Dosya karşılaştırması')+' · '+new Date(time).toLocaleString('tr-TR')+
    ' · '+compared+'/'+scans.length+' karşılaştırma'+(failed?' · '+failed+' hata':'')+
    (compared<scans.length?' · Kapsamı inceleyin':'');
   get('.la-metrics').innerHTML=Object.keys(rules).slice(0,4).map(k=>
    `<button data-kind="${k}"><strong>${fmt(all.filter(r=>r.rules.includes(k)).length)}</strong>${rules[k][0]}</button>`).join('');
   get('.la-scope').open=!!failed||!compared;
   if(dialog.open)dialog.close();
   page=0;draw();
  }
  if(local){
   async function poll(){
    let wait=5000;
    try{
     const res=await fetch('audit?stamp='+encodeURIComponent(unavailable?'':stamp),{cache:'no-store'});
     if(!res.ok)throw Error();
     const data=await res.json();
     if(data.error)throw Error();
     if(data.stamp){unavailable=false;update(data.scans,data.stamp)}
     if(stamp)wait=30000;
    }catch{
     unavailable=true;
     get('[data-save]').disabled=true;
     get('.la-time').textContent='Güncel tarama alınamadı. Varsa önceki sonuçlar gösteriliyor.';
     get('.la-time').classList.add('la-warn');
    }
    setTimeout(poll,wait);
   }
   poll();
  }
  return update;
 }
 return {mount,compare};
})();
const localAudit=document.querySelector('[data-local-audit]');
if(localAudit)LotAudit.mount(localAudit,'local');
