import asyncio,glob
from playwright.async_api import async_playwright
pages=sorted(f[4:] for f in glob.glob('out/**/index.html',recursive=True))
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for W in (390,768,1440):
      pg=await b.new_page(viewport={'width':W,'height':900})
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      for path in pages:
        await pg.goto('http://localhost:8765/'+path);await pg.wait_for_timeout(250)
        r=await pg.evaluate("""()=>{const o=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1&&getComputedStyle(e).position!='fixed'&&!e.closest('.marquee,.nav,.slides')}).slice(0,3).map(e=>e.tagName+'.'+e.className+':'+e.textContent.slice(0,30));return {ow:document.documentElement.scrollWidth>innerWidth,o}}""")
        if r['ow'] or r['o']: print(W,path,r)
      if errs: print(W,'ERR',errs)
      await pg.close()
    await b.close()
asyncio.run(m())
