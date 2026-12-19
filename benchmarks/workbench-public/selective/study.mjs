// SPDX-License-Identifier: Apache-2.0
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {digest} from '../resolution/match.mjs'
const round=x=>Number(x.toFixed(4))
function validate({n,estimate,ci}) {
  assert.ok(n.length===2 && n.every(v=>Number.isSafeInteger(v) && v>0))
  assert.ok(ci.length===2 && ci.every(Number.isFinite) && Number.isFinite(estimate))
  assert.ok(ci[0]<=estimate && estimate<=ci[1] && ci[1]>ci[0])
}
export function calculate({all,like,other,registered,reported,week,analysis,randomised,completion,registry}) {
  for(const group of [all,like,other]) validate(group)
  for(let j=0;j<2;j++)assert.equal(like.n[j]+other.n[j],all.n[j],'Subgroups must partition each arm')
  assert.equal(all.n[0]+all.n[1],randomised)
  assert.equal(randomised,664)
  assert.equal(week,48)
  assert.equal(analysis,'mortality-adjusted ITT')
  assert.deepEqual(completion,[57,57])
  assert.equal(registered,'slope')
  assert.equal(reported,'change at week 48')
  // Sensitivity only. Approximate symmetric normal limits from the printed
  // marginal CIs. A study model interaction test cannot be recovered here.
  const half=g=>(g.ci[1]-g.ci[0])/2
  assert.equal(registry.phoenix.randomised,randomised)
  assert.equal(registry.phoenix.slopeWeeks,week)
  assert.equal(registry.centaur.slopeWeeks,24)
  assert.deepEqual(registry.centaur.analysisN,[87,48])
  const monthly=round(registry.centaur.slopes[0]-registry.centaur.slopes[1])
  assert.equal(monthly,0.42)
  const delta=like.estimate-other.estimate
  const illustrativeBand=rho=>{
    const w=Math.sqrt(half(like)**2+half(other)**2-2*rho*half(like)*half(other))
    return {rho,lower:round(delta-w),upper:round(delta+w)}
  }
  return {centaurMonthlyDifference:monthly,likeTotal:like.n[0]+like.n[1],otherTotal:other.n[0]+other.n[1],
    contrastPoints:round(delta),sensitivity:[-0.5,0,0.5].map(illustrativeBand),
    interactionTest:null, extrapolatedSlope:null, population:'randomised, not observed completers',
    limit:'These illustrative bands assume normality and a specified error correlation. They are not trial-reported interaction intervals. The registry label alone cannot establish an endpoint switch.'}
}
export function extract(c,p) {
  const trial=(study,id)=>{
    const {identificationModule,designModule,statusModule,outcomesModule}=study.protocolSection
    assert.equal(identificationModule.nctId,id)
    const [primary]=outcomesModule.primaryOutcomes
    assert.match(primary.measure,/ALSFRS-R.*Slope Change/)
    assert.match(primary.timeFrame,/^\d+ weeks$/i)
    return {id,edition:statusModule.lastUpdatePostDateStruct.date,
      randomised:designModule.enrollmentInfo.count,slopeWeeks:parseInt(primary.timeFrame,10)}
  }
  const centaur=trial(c,'NCT03127514'),phoenix=trial(p,'NCT05021536')
  const [m]=c.resultsSection.outcomeMeasuresModule.outcomeMeasures
  assert.match(m.title,/ALSFRS-R.*Slope Change/)
  assert.equal(m.paramType,'LEAST_SQUARES_MEAN')
  assert.equal(m.timeFrame.toLowerCase(),centaur.slopeWeeks+' weeks')
  const arms=['AMX0035','Placebo'].map(name=>{
    const groups=m.groups.filter(g=>g.title===name)
    assert.equal(groups.length,1)
    return groups[0].id
  })
  const select=rows=>arms.map(id=>{
    const matches=rows.filter(x=>x.groupId===id)
    assert.equal(matches.length,1)
    const value=matches[0].value
    assert.match(value,/^-?\d+(\.\d+)?$/)
    return Number(value)
  })
  assert.equal(m.denoms.length,1)
  assert.equal(m.classes.length,1)
  assert.equal(m.classes[0].categories.length,1)
  return {centaur:{...centaur,analysisN:select(m.denoms[0].counts),
          slopes:select(m.classes[0].categories[0].measurements)},
    phoenix:{...phoenix,postedResults:p.hasResults}}
}
if(import.meta.main) {
  const record=JSON.parse(readFileSync(new URL('./record.json',import.meta.url)))
  const studies=['centaur','phoenix'].map((id,i)=>{
    const raw=readFileSync(process.argv[i+2])
    assert.equal(digest(raw),record.sources[id].sha256,'Changed registry edition or serialization')
    return JSON.parse(raw)
  })
  assert.deepEqual(extract(...studies),record.observations.registry)
  console.log('CENTAUR and PHOENIX registry snapshots match.')
}
