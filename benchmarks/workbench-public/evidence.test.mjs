// SPDX-License-Identifier: Apache-2.0
import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

const read=f=>readFileSync(new URL(f,import.meta.url),'utf8')
const get=f=>JSON.parse(read(f+'.json'))
const p='R'
const corpus=get('independent/bibliography')
const register=get('source-register')

test('resolve the three capped decisions and preserve both earlier batches',()=>{
  const direct=get('contradictions/data/'+p+'-direct')
  const review=get('contradictions/data/'+p+'-review')
  assert.equal(direct.project,p)
  assert.equal(review.project,p)
  const ids=[1,2,3].map(n=>p+n)
  const seen=new Set()
  for(const list of [direct,review]){
    for(const t of list.sources){
      assert.ok(!seen.has(t.id)&&t.locator.trim())
      seen.add(t.id)
      assert.ok(register.some(x=>x.edition==='contradictions'&&x.case===t.id&&x.url===t.url))
    }
    assert.deepEqual(list.leads.map(x=>x.id).sort(),ids)
    for(const d of list.leads)assert.ok(d.decision.trim()&&d.refs.length&&d.refs.every(id=>seen.has(id)))
  }
  assert.equal(review.leads.filter(t=>t.status==='added').length,p==='A'?1:3)
  assert.equal(review.leads.filter(t=>t.correction).length,{M:1,R:3,A:0}[p])
  for(const e of ['open-research','batched'])assert.equal(get(e+'/observations').length,4)
})

test('match the two record identities per assessment without conflating repeated reports',()=>{
  const cases=get('independent/assessments')
  assert.equal(cases.length,8)
  assert.equal(new Set(cases.map(c=>c.id)).size,8)
  for(const c of cases)assert.deepEqual(corpus.filter(t=>t.id.startsWith(c.id)).map(t=>t.id).sort(),[c.id+'1',c.id+'2'])
  for(const row of corpus){
    assert.equal(new URL(row.url).pathname,'/'+row.pmid+'/')
    assert.match(row.doi,/^10\.\d{4,9}\/\S+$/i)
    assert.match(row.abstractHash,/^[a-f0-9]{64}$/)
    assert.equal(new URL(row.endpoint).hostname,'www.ebi.ac.uk')
  }
})
test('historical batches stay separate and each register entry has a public source',()=>{
  for(const e of ['long-session','three-briefs']){
    const rows=get(e+'/reviewed')
    assert.equal(rows.length,20)
    assert.equal(new Set(rows.map(x=>x.id)).size,20)
    assert.ok(rows.every(x=>x.id.startsWith(p)))
  }
  for(const row of register){
    const u=new URL(row.url)
    assert.ok(u.protocol==='https:'&&!u.username&&!u.password&&!u.hostname.endsWith('.invalid'))
  }
})


test('historical selections remain metadata only and earlier decisions have locators',()=>{
  for(const batch of ['three-briefs','long-session']){
    for(const t of get(batch+'/reviewed'))assert.deepEqual(Object.keys(t).sort(),['id','label','pmid','source'])
  }
  for(const phase of ['direct','review']){
    for(const x of get('exploratory/'+phase)){
      assert.ok(x.refs.every(id=>register.some(s=>s.edition==='exploratory'&&s.case===id&&s.url&&s.locator)))
    }
  }
})
