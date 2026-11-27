"""Build a narrated 1080p product walkthrough from verified browser captures.

Requires macOS say, FFmpeg, Pillow and NumPy. Captures come from the real
dashboard; edits add titles, captions and gentle camera movement, not UI data.
"""
from pathlib import Path
import argparse
import json
import math
import subprocess
import textwrap
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/video"
W, H, FPS = 1920, 1080, 30
VOICE_SPEED = 1.16
BG, WHITE, MINT, MUTED = "#071d18", "#f2faf6", "#58e5b1", "#a2beb3"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

SCENES = [
    dict(title="Where should prevention begin?", tag="REGIONAL HEALTH ATLAS", kind="intro",
         speech="Where should prevention begin? Explore the Regional Health Atlas: a public health evidence explorer connecting disease burden, population, and care access across the United States."),
    dict(title="Start with a state. Choose an indicator.", tag="01 / EXPLORE THE UNITED STATES", source="texas-full.jpg", box=(0,72,1440,901),
         speech="Start with the U.S. lens. Choose any of the fifty states or the District of Columbia, then select diabetes, obesity, asthma, depression, high blood pressure, or COPD."),
    dict(title="2025 evidence, wherever published.", tag="02 / FOLLOW THE ACTUAL DATA YEAR", source="florida-full.jpg", box=(0,72,1440,901),
         speech="Switch to Florida and explore obesity. Current CDC survey observations now extend to twenty twenty five, where published. Every measure keeps its actual observation year visible."),
    dict(title="From a rate to population context.", tag="03 / TEXAS · DIABETES", source="texas-full.jpg", box=(58,1075,660,1740), side="burden",
         speech="Now look at diabetes in Texas. The comparison chart uses an age adjusted rate. The population burden estimate uses the crude rate and the same year's adult population. Those are different measures."),
    dict(title="Put care infrastructure beside burden.", tag="04 / COMPARE ACCESS SIGNALS", source="texas-full.jpg", box=(655,1075,1380,1740), side="capacity",
         speech="Compare listed hospitals, health center sites, and pharmacy organizations per one hundred thousand residents. Peer markers provide context. Directory density does not measure appointment availability or quality."),
    dict(title="Move from the summary to the source.", tag="05 / EXPLORE PUBLIC CARE DIRECTORIES", source="texas-full.jpg", box=(58,1780,1382,2440),
         speech="Open the care directory. Choose hospitals, primary care, or pharmacies, search public organization records, and follow the publisher's source. No patient records are used."),
    dict(title="Read the history. Inspect the forecast.", tag="06 / OBSERVATIONS BEFORE PROJECTIONS", source="texas-full.jpg", box=(58,3085,1382,3725),
         speech="Review the observed history beside a short horizon trend projection. Forecasts are marked separately, with an exploratory uncertainty band and model diagnostics. They are planning baselines, not clinical predictions."),
    dict(title="Compare like with like.", tag="07 / SAME INDICATOR · SAME YEAR", source="california-full.jpg", box=(58,3085,1382,3725),
         speech="Switch to California. Its latest published annual observation is twenty twenty four. The peer comparison uses that same year across states, so newer values are not silently mixed into the ranking."),
    dict(title="A national lens beyond the U.S.", tag="08 / EUROPE · MENA · CANADA · JAPAN", source="global-full.jpg", box=(58,5287,1382,6190),
         speech="Then explore the international country view: seventy countries, fourteen indicators, and more than nineteen thousand official observations. Compare the same year, see gaps, and download the evidence."),
    dict(title="Every conclusion needs an audit trail.", tag="09 / DEFINITIONS · DATES · SOURCES", source="texas-full.jpg", box=(58,6945,1382,7440),
         speech="Definitions, denominators, source dates, and methods stay visible. Older series remain clearly dated. The source code and reproducible data pipeline are available in the public repository."),
    dict(title="Explore the evidence.", tag="REGIONAL HEALTH ATLAS", kind="outro",
         speech="Explore the live atlas. Select a state. Ask a better prevention question. Follow the evidence."),
]


def run(args):
    subprocess.run([str(a) for a in args], check=True, stdout=subprocess.DEVNULL)


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def wrapped(draw, value, xy, width, size, fill=WHITE, bold=False, spacing=12):
    f=font(size,bold); words=value.split(); lines=[]; line=""
    for word in words:
        test=(line+" "+word).strip()
        if draw.textlength(test,font=f)>width and line: lines.append(line);line=word
        else: line=test
    if line:lines.append(line)
    for i,line in enumerate(lines):draw.text((xy[0],xy[1]+i*(size+spacing)),line,font=f,fill=fill)
    return len(lines)*(size+spacing)


def us_map(draw, rect, colour=MINT):
    data=json.loads((ROOT / "docs/assets/globe_geography.json").read_text())
    x,y,w,h=rect
    for feature in data["regions"]["USA"]["features"]:
        if feature["properties"]["area_code"] in {"AK","HI"}:continue
        geom=feature["geometry"]; polygons=[geom["coordinates"]] if geom["type"]=="Polygon" else geom["coordinates"]
        for poly in polygons:
            points=[(x+(lon+125)/59*w,y+(50-lat)/26*h) for lon,lat in poly[0]]
            draw.polygon(points,fill="#164738",outline=colour,width=2)


def slide(i, scene):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    # Quiet grid and consistent product signature.
    for x in range(0,W,80):d.line((x,0,x,H),fill="#0b2820",width=1)
    for y in range(0,H,80):d.line((0,y,W,y),fill="#0b2820",width=1)
    d.rectangle((64,56,76,91),fill=MINT)
    d.text((96,56),scene["tag"],font=font(25,True),fill=MINT)
    d.text((W-350,60),"OPEN DATA / U.S. FOCUS",font=font(19),fill=MUTED)
    if scene.get("kind")=="intro":
        us_map(d,(840,240,930,570))
        wrapped(d,scene["title"],(96,250),800,86,bold=True,spacing=8)
        wrapped(d,"Disease burden.\nPopulation.\nCare access.",(100,510),640,39,fill=MUTED)
        d.text((100,775),"50 STATES + WASHINGTON, D.C.",font=font(27,True),fill=MINT)
        d.text((100,835),"Official aggregate data · Reproducible methods",font=font(25),fill=WHITE)
    elif scene.get("kind")=="outro":
        us_map(d,(1040,310,700,420),"#2c775c")
        wrapped(d,"Explore the evidence.",(96,240),1040,94,bold=True)
        wrapped(d,"Select a state. Ask a better prevention question.",(100,470),960,42,fill=MUTED)
        d.rounded_rectangle((96,640,1130,730),radius=12,fill=MINT)
        d.text((124,668),"pharmacist65.github.io/regional-health-risk-ai",font=font(33,True),fill=BG)
        d.text((100,790),"Built with Python, public data and transparent methods.",font=font(28),fill=WHITE)
        d.text((100,850),"Descriptive planning analysis · No patient-level data",font=font(26),fill=MUTED)
    else:
        wrapped(d,scene["title"],(94,120),1740,53,bold=True)
        crop=Image.open(OUT/scene["source"]).convert("RGB").crop(scene["box"])
        area=(86,225,1834,930)
        if scene.get("side"):
            area=(800,225,1810,930)
            if scene["side"]=="burden":
                wrapped(d,"TEXAS / 2025",(100,270),660,28,fill=MINT,bold=True)
                wrapped(d,"12.4%",(96,350),660,100,bold=True)
                wrapped(d,"Age-adjusted adult prevalence",(100,470),640,30,fill=MUTED)
                wrapped(d,"3.16 million",(96,565),660,70,bold=True)
                wrapped(d,"Estimated adults from the crude rate × same-year population",(100,665),640,30,fill=MUTED)
                wrapped(d,"Planning estimate, not a case count.",(100,820),640,25,fill=MINT)
            else:
                wrapped(d,"PER 100,000 RESIDENTS",(100,270),660,28,fill=MINT,bold=True)
                for yy,label,value,col in [(350,"CMS-listed hospitals","1.48","#4385e8"),(510,"HRSA health center sites","2.41",MINT),(670,"NPPES pharmacy organizations","23.73","#e0ad3f")]:
                    d.text((100,yy),value,font=font(70,True),fill=col);wrapped(d,label,(100,yy+85),650,28,fill=MUTED)
        fitted=ImageOps.contain(crop,(area[2]-area[0]-16,area[3]-area[1]-16),Image.Resampling.LANCZOS)
        x=area[0]+(area[2]-area[0]-fitted.width)//2;y=area[1]+(area[3]-area[1]-fitted.height)//2
        d.rounded_rectangle((x-8,y-8,x+fitted.width+8,y+fitted.height+8),radius=10,fill="#c8d7d1")
        im.paste(fitted,(x,y))
    d.rectangle((0,968,W,H),fill="#04120e")
    d.text((95,1039),"REGIONAL HEALTH ATLAS",font=font(18,True),fill=MUTED)
    d.text((1400,1039),"Evidence explorer · November 2026",font=font(18),fill=MUTED)
    for n in range(len(SCENES)):
        x=880+n*16;d.ellipse((x,1045,x+7,1052),fill=MINT if n==i else "#355248")
    path=OUT/f"scene-{i:02d}.png";im.save(path);return path


def timestamp(seconds, ass=False):
    h=int(seconds//3600);m=int(seconds%3600//60);s=int(seconds%60)
    if ass:return f"{h}:{m:02}:{s:02}.{int(seconds%1*100):02}"
    return f"{h:02}:{m:02}:{s:02},{int(seconds%1*1000):03}"


def prepare_audio():
    for i,s in enumerate(SCENES):
        textfile=OUT/f"voice-{i:02d}.txt";textfile.write_text(s["speech"])
        aiff=OUT/f"voice-{i:02d}.aiff"
        if not aiff.exists() or aiff.stat().st_size<8000:
            run(["say","-v","Samantha","-r","172","-f",textfile,"-o",aiff])
        info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(aiff)]))
        duration=float(info["format"].get("duration",0))
        if duration<1:raise RuntimeError("Speech synthesis returned empty audio; run with permission to access macOS speech service")
        s["speech_duration"]=duration/VOICE_SPEED;s["duration"]=math.ceil((duration/VOICE_SPEED+0.55)*FPS)/FPS
    (OUT/"storyboard.json").write_text(json.dumps(SCENES,indent=2)+"\n")


def prepare_subtitles():
    entries=[];index=1;offset=0
    header="[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: Default,Arial,32,&H00F6FAF2,&H000000FF,&H00122014,&H00122014,0,0,0,0,100,100,0,0,1,1,0,2,90,90,70,1\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
    for i,s in enumerate(SCENES):
        chunks=textwrap.wrap(s["speech"],width=79,break_long_words=False);total=sum(len(c) for c in chunks);position=0;lines=[]
        strip=Image.new("RGB",(W,64*len(chunks)),"#04120e");drawer=ImageDraw.Draw(strip);s["captions"]=[]
        for chunk in chunks:
            start=0.15+s["speech_duration"]*position/total;position+=len(chunk);end=0.15+s["speech_duration"]*position/total
            entries.append(f"{index}\n{timestamp(offset+start)} --> {timestamp(offset+end)}\n{chunk}\n");index+=1
            lines.append(f"Dialogue: 0,{timestamp(start,True)},{timestamp(end,True)},Default,,0,0,0,,{chunk}")
            row=len(s["captions"]);drawer.text((W/2,row*64+14),chunk,font=font(30),fill=WHITE,anchor="mt")
            s["captions"].append({"text":chunk,"start":start,"end":end})
        strip.save(OUT/f"caption-strip-{i:02d}.png")
        (OUT/f"captions-{i:02d}.ass").write_text(header+"\n".join(lines)+"\n")
        offset+=s["duration"]
    (OUT/"regional-health-atlas-linkedin.srt").write_text("\n".join(entries))
    return offset


def music(duration):
    # Original, quiet synthesized ambient pulse. No third-party music or samples.
    sr=44100;t=np.arange(int(duration*sr))/sr;audio=np.zeros_like(t)
    chords=[(130.81,164.81,196.0),(110,130.81,164.81),(87.31,110,130.81),(98,123.47,146.83)]
    beat=60/104
    for i,start in enumerate(np.arange(0,duration,beat*2)):
        mask=(t>=start)&(t<start+beat*2);u=t[mask]-start
        notes=chords[(i//4)%4];env=np.minimum(u/0.05,1)*np.exp(-u/0.75)
        audio[mask]+=sum(np.sin(2*np.pi*f*u)+0.15*np.sin(2*np.pi*f*2*u) for f in notes)*env*0.007
    audio*=np.minimum(t/2,1)*np.minimum((duration-t)/3,1)
    with wave.open(str(OUT/"original-ambient.wav"),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(audio,-1,1)*32767).astype("<i2").tobytes())


def render():
    total=prepare_subtitles();music(total)
    for i,s in enumerate(SCENES):
        picture=slide(i,s);duration=s["duration"];frames=round(duration*FPS)
        expression=str((len(s["captions"])-1)*64)
        for n in reversed(range(len(s["captions"])-1)):
            expression=f"if(lt(t,{s['captions'][n]['end']:.4f}),{n*64},{expression})"
        vf=(f"[0:v]zoompan=z='1+0.012*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1920x1080:fps={FPS}[base];"
            f"[2:v]crop=1920:64:0:'{expression}'[captions];[base][captions]overlay=0:968:shortest=1[v]")
        run(["ffmpeg","-y","-v","error","-loop","1","-framerate",FPS,"-i",picture,
             "-i",OUT/f"voice-{i:02d}.aiff","-loop","1","-framerate",FPS,"-i",OUT/f"caption-strip-{i:02d}.png",
             "-filter_complex",vf,"-map","[v]","-map","1:a","-af",f"atempo={VOICE_SPEED},adelay=150,apad","-t",duration,
             "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-r",FPS,
             "-c:a","aac","-b:a","160k","-ar","44100","-ac","2","-movflags","+faststart",OUT/f"clip-{i:02d}.mp4"])
        print(f"Rendered scene {i+1}/{len(SCENES)} ({duration:.1f}s)",flush=True)
    listing=OUT/"clips.txt";listing.write_text("\n".join(f"file '{OUT / f'clip-{i:02d}.mp4'}'" for i in range(len(SCENES))))
    run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",listing,"-c","copy",OUT/"joined.mp4"])
    run(["ffmpeg","-y","-v","error","-i",OUT/"joined.mp4","-i",OUT/"original-ambient.wav",
         "-filter_complex","[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[voice][1:a]amix=inputs=2:duration=first:weights='1 0.7':normalize=0[a]",
         "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",
         OUT/"regional-health-atlas-linkedin.mp4"])
    print(f"Finished {total:.1f}s / 1920x1080 / {FPS}fps",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--audio-only",action="store_true");args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);prepare_audio()
    if not args.audio_only:render()
