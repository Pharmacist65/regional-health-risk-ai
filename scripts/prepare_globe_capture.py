"""Prepare an isolated local recording copy; production files are not modified.

Run this script, open http://127.0.0.1:8766/capture.html, and click Record globe
tour. The recording controller uses the real dashboard's globe and selections.
Frames advance deterministically so variable rendering time does not make the
camera stutter. Normalize the WebM by frame index before editing.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
CAPTURE=ROOT/'artifacts/video/capture'


def prepare():
    site=CAPTURE/'site';site.mkdir(parents=True,exist_ok=True)
    for name in ['index.html','assets/dashboard.css','assets/dashboard.js','assets/international.js',
                 'assets/regional_data.json','assets/international_data.json','assets/globe_geography.json']:
        target=site/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'docs'/name,target)
    shutil.copytree(ROOT/'docs/assets/facilities',site/'assets/facilities',dirs_exist_ok=True)
    script=site/'assets/dashboard.js';code=script.read_text()
    code=code.replace('rendererConfig: { antialias: true, alpha: true, powerPreference: "high-performance" }',
                      'rendererConfig: { antialias: true, alpha: true, preserveDrawingBuffer: true, powerPreference: "high-performance" }')
    marker='      populateControls();\n      render();\n\n      byId("scope-select")'
    api='''      populateControls();
      render();
      window.captureAtlas = {
        state,
        select: (country, area, metric) => {state.country=country; state.areaCode=area; if(metric)state.metric=metric; showLens(false); populateControls(); render();},
        global: (scope,code) => {selectScope(scope); if(code){byId('area-select').value=code;byId('area-select').dispatchEvent(new Event('change'));}},
        clickRegion: code => state.atlas.selectFeature(state.atlas.features.find(f=>f.properties.kind==='region'&&f.properties.area_code===code)),
        camera:(lat,lng,altitude,duration)=>state.atlas.globe.pointOfView({lat,lng,altitude},duration),
        freeze:()=>{state.atlas.globe.controls().autoRotate=false;}
      };

      byId("scope-select")'''
    if marker not in code:raise RuntimeError('Dashboard changed; review the capture API insertion point')
    script.write_text(code.replace(marker,api,1))
    shutil.copyfile(ROOT/'scripts/capture_globe_tour.html',CAPTURE/'capture.html')


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/capture-output':self.send_error(404);return
        size=int(self.headers['Content-Length'])
        if not 0<size<200_000_000:self.send_error(413);return
        (CAPTURE.parent/'globe-motion.webm').write_bytes(self.rfile.read(size))
        self.send_response(200);self.end_headers();self.wfile.write(b'ok')


if __name__=='__main__':
    prepare();os.chdir(CAPTURE)
    print('Open http://127.0.0.1:8766/capture.html and click Record globe tour.',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8766),Handler).serve_forever()
