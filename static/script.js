'use strict';
const $ = id => document.getElementById(id);
const state = { agents: [], agent: null, id: null, busy: false };
const remembered = key => { try { return localStorage.getItem(key); } catch { return null; } };
function remember(key, value) { try { if (value) localStorage.setItem(key,value); else localStorage.removeItem(key); } catch {} }
async function api(path, method='GET', data) {
  const options = { method, cache: 'no-store' };
  if (data !== undefined) { options.headers = {'Content-Type':'application/json'}; options.body=JSON.stringify(data); }
  const response=await fetch('/api'+path,options);
  const result=await response.json();
  if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
  return result;
}
function status(text) { $('status').textContent=text; }
function setBusy(value) {
  state.busy=value;
  document.querySelectorAll('button').forEach(b=>b.disabled=value);
  $('message').disabled=value;
}
async function run(task) {
  if(state.busy) return;
  setBusy(true); status('Procesando…');
  try { await task(); status('Listo para consultar'); }
  catch(error) { status('Error'); addMessage('error',error.message); }
  finally { setBusy(false); $('message').focus(); }
}
function currentAgent() { return state.agents.find(a=>a.id===state.agent); }
function button(text, className, action, label) {
  const b=document.createElement('button'); b.type='button'; b.className=className; b.textContent=text;
  if(label) {b.title=label;b.setAttribute('aria-label',label);}
  b.disabled=state.busy; b.addEventListener('click',action); return b;
}
function renderAgents() {
  $('agents').replaceChildren();
  for(const a of state.agents) {
    const b=button(a.name,'agent'+(a.id===state.agent?' active':''),()=>run(()=>selectAgent(a.id)));
    const desc=document.createElement('small'); desc.textContent=a.description; b.append(desc); $('agents').append(b);
  }
  $('agent-name').textContent=currentAgent()?.name || 'DiloDigital AI';
}
function empty() { $('messages').replaceChildren(); const p=document.createElement('p'); p.className='empty'; p.textContent='Inicia una conversación con '+(currentAgent()?.name || 'tu asistente')+'.'; $('messages').append(p); }
function addMessage(role,text) {
  $('messages').querySelector('.empty')?.remove();
  const box=document.createElement('article'); box.className='bubble '+(role==='user'?'user':role==='error'?'error':'assistant');
  const label=document.createElement('small'); label.textContent=role==='user'?'Tú':role==='error'?'Error':currentAgent()?.name || 'Asistente';
  const body=document.createElement('div'); body.className='content'; body.textContent=text;
  box.append(label,body); $('messages').append(box); $('messages').scrollTop=$('messages').scrollHeight;
}
async function listHistory() {
  const result=await api('/conversations?agent='+encodeURIComponent(state.agent));
  const items=result.conversations; $('history').replaceChildren();
  if(!items.length) { const p=document.createElement('small'); p.textContent='Todavía no hay conversaciones.'; $('history').append(p); }
  for(const item of items) {
    const row=document.createElement('div'); row.className='history-row'+(item.id===state.id?' selected':'');
    const title=button(item.titulo,'history-title',()=>run(async()=>{await loadChat(item.id);await listHistory();}),item.titulo);
    const rename=button('✎','action',()=>run(async()=>{const value=prompt('Nuevo título',item.titulo);if(!value?.trim())return;await api('/conversations/'+item.id,'PATCH',{titulo:value.trim()});if(state.id===item.id)$('chat-title').textContent=value.trim().slice(0,100);await listHistory();}),'Renombrar conversación');
    const remove=button('×','action',()=>run(async()=>{if(!confirm('¿Ocultar esta conversación del historial local?'))return;await api('/conversations/'+item.id,'DELETE');if(state.id===item.id){state.id=null;remember('dilo-chat-'+state.agent,null);$('chat-title').textContent='Nueva conversación';empty();}await listHistory();}),'Ocultar conversación');
    row.append(title,rename,remove); $('history').append(row);
  }
  return items;
}
async function loadChat(id) {
  const result=await api('/conversations/'+id+'/messages');
  if(result.agent!==state.agent) throw new Error('La conversación pertenece a otro agente.');
  state.id=result.conversation_id; remember('dilo-chat-'+state.agent,state.id); $('chat-title').textContent=result.titulo || 'Conversación';
  empty(); for(const m of result.messages) addMessage(m.rol,m.contenido);
}
async function selectAgent(agent) {
  state.agent=agent;state.id=null;remember('dilo-agent',agent);renderAgents();empty();$('chat-title').textContent='Nueva conversación';
  const items=await listHistory();const previous=remembered('dilo-chat-'+agent);
  if(previous && items.some(i=>i.id===previous)) { await loadChat(previous); await listHistory(); }
}
$('new-chat').addEventListener('click',()=>run(async()=>{
  const result=await api('/conversations/new','POST',{agent:state.agent});
  state.id=result.conversation_id;remember('dilo-chat-'+state.agent,state.id);$('chat-title').textContent=result.titulo;empty();await listHistory();
}));
$('chat-form').addEventListener('submit',event=>{event.preventDefault(); const message=$('message').value.trim(); if(!message||!state.agent||state.busy)return;
  run(async()=>{addMessage('user',message); $('message').value='';let result;
    try { result=await api('/chat','POST',{agent:state.agent,message,conversation_id:state.id}); }
    catch(error){$('message').value=message;throw error;}
    state.id=result.conversation_id;remember('dilo-chat-'+state.agent,state.id);addMessage('assistant',result.reply);
    const items=await listHistory();$('chat-title').textContent=items.find(i=>i.id===state.id)?.titulo || 'Conversación';
  });
});
$('message').addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();$('chat-form').requestSubmit();}});
run(async()=>{const result=await api('/agents');state.agents=result.agents;if(!state.agents.length)throw new Error('No hay agentes disponibles.');const previous=remembered('dilo-agent');await selectAgent(state.agents.some(a=>a.id===previous)?previous:state.agents[0].id);});
