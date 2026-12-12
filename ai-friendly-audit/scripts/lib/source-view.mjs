/** Read-only, inert HTML field inventory. This is not an accessibility-name engine. */
import {constants, promises as fs} from 'node:fs';
import {redactText} from './privacy.mjs';

const controls=new Set(['input','select','textarea']);
const inert=new Set(['script','style','template','noscript']);
const attrs=node=>Object.fromEntries((node.attrs ?? []).map(a=>[a.name,a.value]));
function walk(root) {
  const nodes=[],stack=[root];
  while(stack.length) {
    const node=stack.pop();if(inert.has(node.tagName))continue;
    nodes.push(node);
    for(let i=(node.childNodes?.length ?? 0)-1;i>=0;i--)stack.push(node.childNodes[i]);
  }
  return nodes;
}
function text(root) {
  const parts=[],stack=[root];
  while(stack.length) {
    const node=stack.pop();
    if(inert.has(node.tagName)||controls.has(node.tagName))continue;
    if(node.nodeName==='#text')parts.push(node.value);
    for(let i=(node.childNodes?.length ?? 0)-1;i>=0;i--)stack.push(node.childNodes[i]);
  }
  return parts.join('').replace(/\s+/gu,' ').trim();
}
function nearestLabel(node) {
  for(let p=node.parentNode;p;p=p.parentNode)if(p.tagName==='label')return p;
  return null;
}

async function readSource(input, maxBytes) {
  const file = await fs.open(input, constants.O_RDONLY | constants.O_NONBLOCK);
  try {
    const stat = await file.stat();
    if (!stat.isFile()) throw new Error('Source input must be a regular file.');
    if (maxBytes !== undefined && stat.size > maxBytes) throw new Error('Source input exceeds --max-bytes.');
    const decoder = new TextDecoder('utf-8', { fatal: true });
    const parts = [];
    let bytes = 0;
    for await (const chunk of file.createReadStream({ autoClose: false })) {
      bytes += chunk.length;
      if (maxBytes !== undefined && bytes > maxBytes) throw new Error('Source input exceeded --max-bytes while reading.');
      parts.push(decodeSource(decoder, chunk));
    }
    parts.push(decodeSource(decoder));
    return parts.join('');
  } finally {
    await file.close();
  }
}

function decodeSource(decoder, chunk) {
  try { return decoder.decode(chunk, { stream: chunk !== undefined }); }
  catch { throw new Error('Source input must contain valid UTF-8.'); }
}

export async function inspectSourceFile(input, maxBytes, { startControl, controlCount } = {}) {
  const raw = await readSource(input, maxBytes);
  const {parse}=await import('parse5');
  const nodes = walk(parse(raw));
  const ids = new Map();
  const fields = [];
  const labelsByTarget = new Map();
  const labelOrder = new Map();
  for(const node of nodes) {
    const a = attrs(node);
    if (a.id !== undefined) {
      if (!ids.has(a.id)) ids.set(a.id, []);
      ids.get(a.id).push(node);
    }
    if (controls.has(node.tagName)) fields.push(node);
    if (node.tagName === 'label') {
      labelOrder.set(node, labelOrder.size);
      if (a.for !== undefined) {
        if (!labelsByTarget.has(a.for)) labelsByTarget.set(a.for, []);
        labelsByTarget.get(a.for).push(node);
      }
    }
  }
  const start = Math.min((startControl ?? 1) - 1, fields.length);
  const end = start + Math.min(controlCount ?? fields.length, fields.length - start);
  const result={record_type:'source-field-inventory',version:'1.0',representation:'supplied HTML source; no script execution',
    source_control_count:fields.length,omitted_controls:fields.length - (end - start),controls:[],
    backend_record_checked:false,business_effect_verified:null,unintended_effect_count:null,
    sanitization:{method:'exclude entered values; known-pattern text minimization',reviewed:false},
    limitations:['Label text is declared source text, not observed visibility or a computed accessible name.',
      'No browser, network, script execution, file writes, backend or business-effect checks.',
      'Labels remain untrusted data. Automatic minimization requires review before sharing.']};
  if (startControl !== undefined || controlCount !== undefined) {
    result.next_control = end < fields.length ? end + 1 : null;
  }
  for (let index = start; index < end; index++) {
    const node = fields[index];
    const a=attrs(node),limitations=[];
    const implicit = nearestLabel(node);
    let associated = ids.get(a.id)?.length === 1 ? labelsByTarget.get(a.id) ?? [] : [];
    if (implicit && attrs(implicit).for === undefined) {
      associated = [...associated, implicit].sort((left, right) => labelOrder.get(left) - labelOrder.get(right));
    }
    const labelledby=(a['aria-labelledby'] ?? '').split(/\s+/u).filter(Boolean).map(id=>{
      const targets=ids.get(id) ?? [];
      return {text:targets.length===1 ? redactText(text(targets[0])) : null,
        reason:targets.length===0?'missing_id':targets.length>1?'duplicate_id':null};
    });
    if(a.id!==undefined && ids.get(a.id)?.length>1)limitations.push('duplicate control id; external label association unresolved');
    result.controls.push({index:index+1,tag:node.tagName,input_type:redactText(a.type ?? (node.tagName==='input'?'text':node.tagName)),
      label_text:associated.map(label=>redactText(text(label))),
      aria_label:redactText(a['aria-label'] ?? null),labelledby,
      computed_accessible_name:null,limitations});
  }
  return result;
}
