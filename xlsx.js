/* Küçük, bağımlılıksız OOXML yazıcısı. Metin hücreleri formüle dönüşmez. */
function excelFile(name, sheets) {
 const bytes=s=>new TextEncoder().encode(s);
 const b16=n=>[n&255,(n>>>8)&255], b32=n=>[...b16(n),...b16(n>>>16)];
 const crcTable=Array.from({length:256},(_,i)=>{for(let n=0;n<8;n++)i=i&1?0xedb88320^(i>>>1):i>>>1;return i});
 const parts=[],dir=[];let offset=0,bytesInDir=0;
 function add(path,xml){
  const file=bytes(path),body=bytes('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'+xml);
  let crc=-1;for(const n of body)crc=crcTable[(crc^n)&255]^(crc>>>8);
  const common=[...b16(20),0,0,0,0,0,0,33,0,...b32(~crc),...b32(body.length),...b32(body.length),...b16(file.length),0,0];
  const head=new Uint8Array([80,75,3,4,...common,...file]);
  const central=new Uint8Array([80,75,1,2,20,0,...common,0,0,0,0,0,0,0,0,0,0,...b32(offset),...file]);
  parts.push(head,body);dir.push(central);offset+=head.length+body.length;bytesInDir+=central.length
 }
 const esc=s=>String(s).replace(/[\x00-\x08\x0B\x0C\x0E-\x1F]/g,'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main',rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships',rels='http://schemas.openxmlformats.org/package/2006/relationships';
 const type='application/vnd.openxmlformats-officedocument.spreadsheetml.';
 const each=fn=>sheets.map(([s],i)=>fn(i+1,esc(s))).join('');
 add('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="'+type+'sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="'+type+'styles+xml"/>'+each(i=>'<Override PartName="/xl/worksheets/sheet'+i+'.xml" ContentType="'+type+'worksheet+xml"/>')+'</Types>');
 add('_rels/.rels','<Relationships xmlns="'+rels+'"><Relationship Id="rId1" Type="'+rel+'/officeDocument" Target="xl/workbook.xml"/></Relationships>');
 add('xl/workbook.xml','<workbook xmlns="'+ns+'" xmlns:r="'+rel+'"><sheets>'+each((i,s)=>'<sheet name="'+s+'" sheetId="'+i+'" r:id="rId'+i+'"/>')+'</sheets></workbook>');
 add('xl/_rels/workbook.xml.rels','<Relationships xmlns="'+rels+'">'+each(i=>'<Relationship Id="rId'+i+'" Type="'+rel+'/worksheet" Target="worksheets/sheet'+i+'.xml"/>')+'<Relationship Id="styles" Type="'+rel+'/styles" Target="styles.xml"/></Relationships>');
 add('xl/styles.xml','<styleSheet xmlns="'+ns+'"><fonts count="2"><font><sz val="10"/><name val="Calibri"/></font><font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF15374B"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFill="1" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>');
 sheets.forEach(([title,head,rows],index)=>{
  if(rows.length>1048575||head.length>26)throw Error('Excel sınırı aşıldı. Filtreyi daraltın.');
  const cols=head.map((h,j)=>{const w=rows.slice(0,200).reduce((m,r)=>Math.max(m,String(r[j]??'').length),h.length);return '<col min="'+(j+1)+'" max="'+(j+1)+'" width="'+Math.min(65,Math.max(13,w+4))+'" customWidth="1"/>'}).join('');
  const data=[head,...rows].map((row,i)=>'<row r="'+(i+1)+'"'+(!i?' ht="24" customHeight="1"':'')+'>'+row.map((x,j)=>{
   const tag='<c r="'+String.fromCharCode(65+j)+(i+1)+'" s="'+(i?0:1)+'"';
   return typeof x==='number'&&Number.isFinite(x)?tag+'><v>'+x+'</v></c>':tag+' t="inlineStr"><is><t xml:space="preserve">'+esc(x??'')+'</t></is></c>'
  }).join('')+'</row>').join('');
  add('xl/worksheets/sheet'+(index+1)+'.xml','<worksheet xmlns="'+ns+'"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>'+cols+'</cols><sheetData>'+data+'</sheetData><autoFilter ref="A1:'+String.fromCharCode(64+head.length)+(rows.length+1)+'"/></worksheet>')
 });
 const end=new Uint8Array([80,75,5,6,0,0,0,0,...b16(dir.length),...b16(dir.length),...b32(bytesInDir),...b32(offset),0,0]);
 const url=URL.createObjectURL(new Blob([...parts,...dir,end],{type:type+'sheet'}));
 const link=document.createElement('a');link.href=url;link.download=name+'.xlsx';link.click();setTimeout(()=>URL.revokeObjectURL(url),30000)
}

