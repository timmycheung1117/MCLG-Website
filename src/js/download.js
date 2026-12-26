
function download(id,infoId,hashId,ipaName,prefix,count,size,saveId){
const getIPA=document.getElementById(id),info=document.getElementById(infoId);
const hash=document.getElementById(hashId).textContent;
getIPA.onclick=async()=>{
 if(getIPA.dataset.ready){document.getElementById(saveId).click();return}
 getIPA.disabled=true;
 try{
  const parts=[]; let received=0;
  const start=Date.now();
  function update(n){
   received+=n;
   const seconds=Math.ceil((size-received)*(Date.now()-start)/1000/received);
   const eta=seconds>60?Math.floor(seconds/60)+' 分 '+seconds%60+' 秒':Math.max(1,seconds)+' 秒';
   info.textContent=(received/1048576).toFixed(1)+' / '+(size/1048576).toFixed(1)+' MB · 剩余约 '+eta;
  }
  for(let i=0;i<count;i++){
   info.textContent='正在获取安装包 '+(i+1)+' / '+count+'，请保持页面打开';
   const r=await fetch(prefix+i+'.bin',{cache:'no-store'});
   if(!r.ok)throw Error();
   if(r.body?.getReader){
    const reader=r.body.getReader();
    for(;;){
     const {done,value}=await reader.read();
     if(done)break;
     parts.push(value);update(value.byteLength);
    }
   }else{const part=await r.arrayBuffer();parts.push(part);update(part.byteLength)}
  }
  if(received!==size)throw Error();
  info.textContent='正在校验安装包…';
  const file=new Blob(parts,{type:'application/octet-stream'});
  parts.length=0;
  const digest=await crypto.subtle.digest('SHA-256',await file.arrayBuffer());
  if(Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('')!==hash)throw Error();
  const save=document.createElement('a');save.href=URL.createObjectURL(file);save.download=ipaName;save.id=saveId;
  document.body.appendChild(save);getIPA.dataset.ready='true';getIPA.textContent='保存 IPA';
  info.textContent='校验通过。如未弹出下载提示，请点「保存 IPA」。';save.click();
 }catch(e){info.textContent='下载或校验失败，请检查网络并使用新版 Safari 重试。';getIPA.textContent='重新下载'}
 finally{getIPA.disabled=false}
};
}
download('get-ipa','ipa-info','ipa-sha','MCLG-Horizon.ipa','horizon-0.2-',{{H_COUNT}},{{H_SIZE}},'save-ipa');
download('old-ipa','old-info','old-sha','MCLG-iOS-0.1.ipa','ios-0.1-',4,{{IPA_SIZE}},'save-old');
