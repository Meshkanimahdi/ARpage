// Pure policy, no network. All timestamps UTC epoch seconds. Input from trusted adapters only.
function plan(ctx, items) {
  const {tenant,account,kind,now,start,end,slot,profile,mode}=ctx
  const stop=(reason)=>({action:'HOLD',reason})
  if (![tenant,account,slot,profile].every(x=>typeof x==='string' && x.trim()) ||
      !['reel','carousel'].includes(kind) || ![now,start,end].every(Number.isSafeInteger) ||
      end<=start || !['preview','live'].includes(mode)) return stop('invalid-context')
  if (ctx.enabled!==true || ctx.liveAccount!==account) return stop('identity-or-pause')
  if (ctx.state==='PUBLISHED') return {action:ctx.label===true?'DONE':'READ_LABEL_ONLY'}
  if (['SENT','RECONCILE'].includes(ctx.state)) return {action:'RECONCILE_ONLY'}
  if (ctx.state!=='EMPTY') return stop('slot-locked')
  if (now<start || now>=end) return stop('outside-window')
  const pool=items.filter(x=>x.tenant===tenant && x.account===account && x.kind===kind &&
    x.profile===profile && x.status==='READY' && typeof x.id==='string' && x.id.trim() &&
    Number.isSafeInteger(x.ready) && Number.isSafeInteger(x.expires) && x.ready<=now && x.expires>now &&
    /^[a-f0-9]{64}$/.test(x.sha) && x.sha===x.reviewedSha &&
    ['facts','rights','brand','technical','disclosure','approval','fresh','unique'].every(k=>x.qa?.[k]===true))
    .sort((a,b)=>a.ready-b.ready || a.id.localeCompare(b.id))
  if(!pool.length) return stop('no-valid-package')
  return {action:mode==='live'?'REQUEST_ATOMIC_CLAIM':'PREVIEW',id:pool[0].id,sha:pool[0].sha}
}

function test(){
 const c={tenant:'t',account:'a',liveAccount:'a',enabled:true,slot:'s',state:'EMPTY',mode:'preview',profile:'v1',kind:'reel',now:10,start:9,end:15}
 const sha='a'.repeat(64)
 const x={...c,id:'x',ready:4,expires:11,sha,reviewedSha:sha,status:'READY',qa:{facts:true,rights:true,brand:true,technical:true,disclosure:true,approval:true,fresh:true,unique:true}}
 let n=0
 function check(actual,want){if(actual!==want)throw Error('test '+(n+1)+' expected '+want+' got '+actual);n++}
 for(const patch of [{tenant:'z'},{account:'b'},{profile:'old'},{kind:'carousel'},{expires:10},{ready:12},{reviewedSha:'z'},{status:'DRAFT'}])
   check(plan(c,[{...x,...patch}]).action,'HOLD')
 for(const k of Object.keys(x.qa))check(plan(c,[{...x,qa:{...x.qa,[k]:false}}]).action,'HOLD')
 for(const patch of [{enabled:false},{liveAccount:'b'},{now:15},{now:8},{state:'RESERVED'},{mode:'unknown'}])
   check(plan({...c,...patch},[x]).action,'HOLD')
 check(plan(c,[x]).action,'PREVIEW')
 check(plan({...c,mode:'live'},[x]).action,'REQUEST_ATOMIC_CLAIM')
 check(plan(c,[{...x,id:'expired',ready:1,expires:9},x,{...x,id:'oldest',ready:2}]).id,'oldest')
 check(plan({...c,state:'SENT'},[x]).action,'RECONCILE_ONLY')
 check(plan({...c,state:'PUBLISHED'},[x]).action,'READ_LABEL_ONLY')
 check(plan({...c,state:'PUBLISHED',label:true},[]).action,'DONE')
 return n
}
export {plan,test}
