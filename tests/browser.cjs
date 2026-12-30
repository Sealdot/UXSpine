// Optional QA dependency. Pass a local Playwright installation via PLAYWRIGHT.
const {chromium}=require(process.env.PLAYWRIGHT || 'playwright')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
;(async()=>{
const b=await chromium.launch({headless:true,...(process.env.CHANNEL?{channel:process.env.CHANNEL}:{})})
try {
for (const root of process.argv.slice(2)){
 const review=JSON.parse(fs.readFileSync(path.join(root,'review.json')))
 const raw=JSON.parse(fs.readFileSync(path.join(root,'raw/entries.json')))
 const md=fs.readFileSync(path.join(root,'output/report.md'),'utf8').replace(/&#(\d+);/g,(_,x)=>String.fromCharCode(+x))
 const ctx=await b.newContext({offline:true})
 const page=await ctx.newPage(),errors=[]
 page.on('pageerror',err=>errors.push(err.message))
 page.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
 page.on('dialog',d=>{errors.push('dialog');d.dismiss()})
 page.setDefaultTimeout(3000)
 await page.goto(pathToFileURL(path.resolve(root,'output/report.html')).href)
 for(const width of [1360,390]){
  await page.setViewportSize({width,height:850})
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width)
  assert.equal(await page.locator('article').count(),review.issues.length)
  assert(await page.evaluate(()=>[...document.links].every(a=>a.hash&&document.getElementById(a.hash.slice(1)))))
  for(const state of ['已证实','已排除','待核','设计提议']){
   await page.selectOption('select',{label:state})
   assert.equal(await page.locator('article:visible').count(),review.issues.filter(x=>x.state===state).length)
  }
  await page.selectOption('select','')
  for(const i of review.issues){
   assert(md.includes('### '+i.id+' · '+i.title+'\n\n'+i.state+' · '+i.action))
   assert.equal(await page.locator('#k-'+i.id).locator('..').getAttribute('data-state'),i.state)
  }
  for(const f of raw)assert(md.includes('### '+f.id+' · '))
  await page.fill('input','NO_MATCH_HERE')
  assert.equal(await page.locator('article:visible').count(),0)
  await page.fill('input','')
  const d=page.locator('article details').first()
  if(!await d.getAttribute('open') && !await d.evaluate(x=>x.open))await d.locator('summary').click()
  assert(await d.evaluate(x=>x.open))
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width)
  await page.locator('article a[href^="#k-"]').first().click()
  assert(page.url().includes('#k-'))
 }
 assert.deepEqual(errors,[])
 console.log(path.basename(root),review.issues.length,'issues',raw.length,'sources · offline OK 1360/390')
 await ctx.close()
}
}finally{await b.close()}
})()
