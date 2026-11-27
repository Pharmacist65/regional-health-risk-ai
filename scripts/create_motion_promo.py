"""Edit the native WebGL capture into a short, narrated LinkedIn advert.

Run prepare_globe_capture.py and generate_promo_voice.py first. Uses a native
60 fps globe capture, neural male narration and verified screenshot layouts.
"""
from pathlib import Path
import json
import math
import shutil
import subprocess
import textwrap

import create_linkedin_video as design
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/video'
OUT=SOURCE/'motion-v2'
FPS=60
SCENES=[
    dict(title='A world of data. A clearer perspective.',tag='REGIONAL HEALTH ATLAS',start=0,length=7,duration=7,
         speech='Public health data tells us more when we can explore it in context.'),
    dict(title='Start with the United States.',tag='EXPLORE THE MAP',start=7,length=11,duration=11,
         speech='Start with the United States. Select a state on the globe, choose a health indicator, and explore the evidence behind the numbers.'),
    dict(title='Change the disease. Reveal the pattern.',tag='TEXAS TO FLORIDA',start=18,length=13,duration=13,
         speech='Here is Texas. Start with diabetes, then switch to obesity. Move across to Florida and see how the state profile changes, with the observation year kept in view.'),
    dict(title='From a rate to population context.',tag='TEXAS / DIABETES',source='texas-full.jpg',box=(58,1075,660,1740),side='burden',duration=11,
         speech='In Texas, examine population burden beside prevalence. Age adjusted rates support comparison. Estimated affected adults use crude prevalence and the same year\'s adult population.'),
    dict(title='Put care infrastructure beside burden.',tag='EXPLORE ACCESS SIGNALS',source='texas-full.jpg',box=(655,1075,1380,1740),side='capacity',duration=10,
         speech='Look beyond the rate. Compare listed hospitals, health center sites, and pharmacies per resident. Explore public care directories and their official sources.'),
    dict(title='Read the history. Inspect the forecast.',tag='OBSERVATIONS BEFORE PROJECTIONS',source='texas-full.jpg',box=(58,3085,1382,3725),duration=12,
         speech='Follow the observed history. Compare states in the same year. Inspect short horizon trend projections, clearly separated from observations, with model diagnostics and an exploratory uncertainty band.'),
    dict(title='Keep the real data year in view.',tag='CALIFORNIA / LATEST PUBLISHED',start=31,length=7,duration=9,
         speech='In California, the latest annual observation is twenty twenty four. Comparisons use that same year, so you can see exactly what the data represents.'),
    dict(title='Then widen your perspective.',tag='EUROPE / MENA / CANADA / JAPAN',start=46,length=7,duration=10,
         speech='Broaden the view across Europe, the Middle East and North Africa, Canada and Japan. Seventy countries. Fourteen indicators. Source definitions, missing data, and downloadable evidence.'),
    dict(title='Explore the evidence.',tag='REGIONAL HEALTH ATLAS',kind='outro',duration=7,
         speech='Try the Regional Health Atlas. Pick a state, explore a question, and follow the sources. I would love to hear what you think.'),
]


def run(args):subprocess.run([str(a) for a in args],check=True,stdout=subprocess.DEVNULL)


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    for i,s in enumerate(SCENES):
        p=OUT/f'voice-{i:02d}.wav'
        if not p.exists():raise RuntimeError('Run generate_promo_voice.py before rendering')
        raw=float(json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(p)]))['format']['duration'])
        s['speech_duration']=raw
        s['duration']=math.ceil(max(s['duration'],s['speech_duration']+0.55)*FPS)/FPS
    (OUT/'storyboard.json').write_text(json.dumps(SCENES,indent=2)+'\n')


def render():
    design.SCENES=SCENES
    elapsed=0;srt=[];number=1
    for i,s in enumerate(SCENES):
        words=json.loads((OUT/f'voice-{i:02d}.json').read_text())['words']
        groups=[];current=[]
        for word in words:
            if current and len(' '.join(w['text'] for w in current+[word]))>72:
                groups.append(current);current=[]
            current.append(word)
        if current:groups.append(current)
        chunks=[' '.join(w['text'] for w in group) for group in groups]
        strip=Image.new('RGB',(1920,64*len(chunks)),'#04120e');draw=ImageDraw.Draw(strip);ends=[]
        for n,chunk in enumerate(chunks):
            start=.15+groups[n][0]['start'];end=.15+groups[n][-1]['end'];ends.append(end)
            draw.text((960,n*64+14),chunk,font=design.font(30),fill=design.WHITE,anchor='mt')
            srt.append(f'{number}\n{design.timestamp(elapsed+start)} --> {design.timestamp(elapsed+end)}\n{chunk}\n');number+=1
        caption=OUT/f'caption-{i:02d}.png';strip.save(caption)
        expr=str((len(chunks)-1)*64)
        for n in reversed(range(len(chunks)-1)):expr=f'if(lt(t,{ends[n]:.4f}),{n*64},{expr})'
        inputs=[];duration=s['duration']
        if 'start' in s:
            inputs=['-ss',s['start'],'-t',s['length'],'-i',SOURCE/'globe-motion-v2.mp4']
            # Preserve native 60 fps cadence: never stretch footage to fit a
            # narration, which repeats frames at an uneven cadence. A deliberate
            # still at the end lets the viewer finish reading instead.
            hold=max(0,duration-s['length'])
            base=f'[0:v]setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={hold},setsar=1[base]'
        else:
            # Layout helpers read the verified browser screenshots in SOURCE.
            design.SCENES=SCENES
            picture=design.slide(i,s)
            inputs=['-loop','1','-framerate',FPS,'-i',picture]
            # Locked framing avoids integer crop-coordinate jitter in zoompan.
            base='[0:v]setsar=1[base]'
        filters=f"{base};[2:v]crop=1920:64:0:'{expr}'[captions];[base][captions]overlay=0:968[v]"
        run(['ffmpeg','-y','-v','error',*inputs,'-i',OUT/f'voice-{i:02d}.wav','-loop','1','-framerate',FPS,'-i',caption,
             '-filter_complex',filters,'-map','[v]','-map','1:a','-af','adelay=150,apad',
             '-t',duration,'-c:v','libx264','-crf','18','-preset','fast','-pix_fmt','yuv420p','-r',FPS,
             '-c:a','aac','-ar','48000','-ac','2','-b:a','160k','-movflags','+faststart',OUT/f'clip-{i:02d}.mp4'])
        elapsed+=duration;print(f'Edited motion scene {i+1}/{len(SCENES)}',flush=True)
    (OUT/'regional-health-atlas-motion-v2.srt').write_text('\n'.join(srt))
    listing=OUT/'clips.txt';listing.write_text('\n'.join(f"file '{OUT/f'clip-{i:02d}.mp4'}'" for i in range(len(SCENES))))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',listing,'-c','copy',OUT/'joined.mp4'])
    design.music(elapsed)
    run(['ffmpeg','-y','-v','error','-i',OUT/'joined.mp4','-i',SOURCE/'original-ambient.wav',
         '-filter_complex',"[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[voice][1:a]amix=inputs=2:duration=first:weights='1 0.3':normalize=0[a]",
         '-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-ar','48000','-ac','2','-b:a','192k','-movflags','+faststart',
         OUT/'regional-health-atlas-motion-v2.mp4'])
    print(f'Finished motion promo: {elapsed:.2f}s',flush=True)


if __name__=='__main__':
    import sys
    prepare()
    if '--audio-only' not in sys.argv:render()
