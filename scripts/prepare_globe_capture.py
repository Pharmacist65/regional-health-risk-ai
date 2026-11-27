"""Prepare an isolated local recording copy; production files are not modified.

Run this script, open http://127.0.0.1:8766/capture.html, and click Record globe
tour. The recording controller uses the real dashboard's globe and selections.
Every deterministic 60 fps frame is saved as PNG before the next frame starts,
so encoder backpressure cannot drop frames. Encode the PNG sequence for editing.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import argparse
import os
from pathlib import Path
import re
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
CAPTURE=ROOT/'artifacts/video/capture'
OUTPUT_NAME='globe-motion-v2.webm'


def prepare():
    site=CAPTURE/'site';site.mkdir(parents=True,exist_ok=True)
    for name in ['index.html','assets/dashboard.css','assets/dashboard.js','assets/international.js',
                 'assets/regional_data.json','assets/international_data.json','assets/globe_geography.json']:
        target=site/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'docs'/name,target)
    shutil.copytree(ROOT/'docs/assets/facilities',site/'assets/facilities',dirs_exist_ok=True)
    script=site/'assets/dashboard.js';code=script.read_text()
    code=code.replace('rendererConfig: { antialias: true, alpha: true, powerPreference: "high-performance" }',
                      'rendererConfig: { antialias: true, alpha: true, preserveDrawingBuffer: true, powerPreference: "high-performance" }')
    # During capture there must be exactly one camera writer. Disable the
    # application's focus tweens before it initializes, including the first one.
    code='window.captureMode = true;\n'+code
    code=code.replace('if (countryChanged) this.focusCountry(country);','if (countryChanged && !window.captureMode) this.focusCountry(country);')
    code=code.replace('if (changed) this.globe.pointOfView(', 'if (changed && !window.captureMode) this.globe.pointOfView(')
    marker='      populateControls();\n      render();\n\n      byId("scope-select")'
    api='''      populateControls();
      render();
      window.captureAtlas = {
        state,
        select: (country, area, metric) => {state.country=country; state.areaCode=area; if(metric)state.metric=metric; showLens(false); populateControls(); render();},
        global: (scope,code) => {selectScope(scope); if(code){byId('area-select').value=code;byId('area-select').dispatchEvent(new Event('change'));}},
        clickRegion: code => state.atlas.selectFeature(state.atlas.features.find(f=>f.properties.kind==='region'&&f.properties.area_code===code)),
        camera:(lat,lng,altitude)=>{
          const g=state.atlas.globe,p=g.getCoords(lat,lng,altitude),c=g.camera();
          c.position.set(p.x,p.y,p.z);c.up.set(0,1,0);c.lookAt(0,0,0);c.updateMatrixWorld();
        },
        freeze:()=>{
          const g=state.atlas.globe;g.controls().autoRotate=false;
          g.controls().enabled=false;g.controls().enableDamping=false;
          state.atlas.reducedMotion=true;g.pauseAnimation();
        }
      };

      byId("scope-select")'''
    if marker not in code:raise RuntimeError('Dashboard changed; review the capture API insertion point')
    script.write_text(code.replace(marker,api,1))
    shutil.copyfile(ROOT/'scripts/capture_globe_tour.html',CAPTURE/'capture.html')


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        if self.command!='POST':super().log_message(format,*args)

    def do_POST(self):
        match=re.fullmatch(r'/capture-frame/(\d{5})',self.path)
        if match:
            size=int(self.headers['Content-Length'])
            if not 0<size<8_000_000:self.send_error(413);return
            frames=CAPTURE.parent/'frames-v2';frames.mkdir(exist_ok=True)
            (frames/f'frame-{match[1]}.png').write_bytes(self.rfile.read(size))
            self.send_response(200);self.end_headers();self.wfile.write(b'ok');return
        if self.path=='/capture-complete':
            size=int(self.headers['Content-Length'])
            (CAPTURE.parent/'frames-v2/manifest.json').write_bytes(self.rfile.read(size))
            self.send_response(200);self.end_headers();self.wfile.write(b'ok');return
        if self.path!='/capture-output':self.send_error(404);return
        size=int(self.headers['Content-Length'])
        if not 0<size<200_000_000:self.send_error(413);return
        (CAPTURE.parent/OUTPUT_NAME).write_bytes(self.rfile.read(size))
        self.send_response(200);self.end_headers();self.wfile.write(b'ok')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8766)
    args=parser.parse_args()
    prepare();os.chdir(CAPTURE)
    print(f'Open http://127.0.0.1:{args.port}/capture.html and click Record globe tour.',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
