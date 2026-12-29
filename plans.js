(()=>{
 const plans=[],pick=$('pick'),box=$('steps');
 let current=null;
 const fields=['company','closing','opening'];
 function draw(){
  box.replaceChildren();const list=current?.steps||[];
  $('progress').textContent=list.filter(x=>x.done).length+' / '+list.length+' tamamlandı';
  $('save').disabled=!plans.length;$('stepAdd').disabled=$('remove').disabled=$('edit').disabled=!current;
  list.forEach((s,i)=>{
   const row=document.createElement('div');row.className='flex';row.style.marginTop='8px';
   const done=document.createElement('input');done.type='checkbox';done.checked=s.done;done.ariaLabel='Tamamlandı';done.onchange=()=>{s.done=done.checked;draw()};
   const name=document.createElement('input');name.value=s.name;name.style.flex='1';name.maxLength=120;name.ariaLabel='Aşama adı';name.onchange=()=>{s.name=name.value.trim()||s.name;name.value=s.name};
   row.append(done,name);
   for(const [label,j] of [['Yukarı',i-1],['Aşağı',i+1],['Sil',null]]){
    const btn=document.createElement('button');btn.textContent=label;btn.disabled=j!==null&&(j<0||j>=list.length);
    btn.onclick=()=>{list.splice(i,1);if(j!==null)list.splice(j,0,s);draw()};row.append(btn)
   }
   box.append(row)
  })
 }
 function select(plan){
  current=plan;
  pick.replaceChildren(new Option('Yeni tanım',''),...plans.map((p,i)=>new Option(p.company+' · '+p.closing+' → '+p.opening,i)));
  pick.value=plan?String(plans.indexOf(plan)):'';
  for(const f of fields)$(f).value=plan?.[f]||'';
  $('newStep').value='';$('subtitle').textContent=plan?pick.selectedOptions[0].text:'Kapanış → Açılış';
  $('reset').click();document.dispatchEvent(new Event('planchange'));draw()
 }
 pick.onchange=()=>select(plans[pick.value]||null);
 function apply(edit){
  const p=Object.fromEntries(fields.map(f=>[f,$(f).value.trim()]));
  if(fields.some(f=>!p[f]))return alert('Firma ve iki dönem adını girin.');
  if(edit){Object.assign(current,p);select(current)}
  else{p.steps=[];plans.push(p);select(p)}
 }
 $('create').onclick=()=>apply(false);$('edit').onclick=()=>apply(true);
 $('remove').onclick=()=>{if(confirm('Tanım ve aşamaları kaldırılsın mı?')){plans.splice(plans.indexOf(current),1);select(null)}};
 $('stepAdd').onclick=()=>{const name=$('newStep').value.trim();if(name){current.steps.push({name,done:false});$('newStep').value='';draw()}};
 $('save').onclick=()=>{
  const a=document.createElement('a');a.download='LOGO-360-plan.json';a.href=URL.createObjectURL(new Blob([JSON.stringify(plans)],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)
 };
 $('restore').onchange=async e=>{
  try{
   const data=JSON.parse(await e.target.files[0].text());
   const valid=x=>typeof x==='string'&&x.trim()&&x.length<=120;
   if(!Array.isArray(data)||!data.length||!data.every(p=>fields.every(f=>valid(p[f]))&&Array.isArray(p.steps)&&p.steps.every(s=>valid(s.name)&&typeof s.done==='boolean')))throw Error();
   for(const p of data)plans.push({company:p.company,closing:p.closing,opening:p.opening,steps:p.steps.map(({name,done})=>({name,done}))});
   select(plans[plans.length-data.length])
  }catch{alert('Plan dosyasını kontrol edin.')}finally{e.target.value=''}
 };
 draw()
})();
