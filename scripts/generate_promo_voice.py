"""Generate consistent US male narration locally with Kokoro ONNX.

Media-only dependencies: kokoro-onnx, soundfile, numpy. Model and voices are
from the publisher's model-files-v1.1 release; weights are Apache 2.0. They
stay in ignored artifacts/video/tts-model and are not application dependencies.
"""
from pathlib import Path
import hashlib
import json
import re

import numpy as np
import onnxruntime as rt
import soundfile as sf
from kokoro_onnx import Kokoro
from create_motion_promo import SCENES

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'artifacts/video/motion-v2'
MODEL=ROOT/'artifacts/video/tts-model/kokoro-v1.0.onnx'
VOICES=ROOT/'artifacts/video/tts-model/voices-v1.0.bin'
VOICE='am_michael'
SPEED=1.0


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rt.disable_telemetry_events()
    options=rt.SessionOptions();options.intra_op_num_threads=4
    session=rt.InferenceSession(str(MODEL),sess_options=options,providers=['CPUExecutionProvider'])
    engine=Kokoro.from_session(session,str(VOICES))
    model_hash=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    for index,scene in enumerate(SCENES):
        name=f'voice-{index:02d}';path=OUT/f'{name}.wav';metadata=OUT/f'{name}.json'
        digest=hashlib.sha256(f'{model_hash}\n{VOICE}\n{SPEED}\n{scene["speech"]}'.encode()).hexdigest()
        if path.exists() and metadata.exists() and json.loads(metadata.read_text()).get('sha256')==digest:
            continue
        audio=[];words=[];segments=[];elapsed=0
        sentences=re.split(r'(?<=[.!?])\s+',scene['speech'])
        for i,sentence in enumerate(sentences):
            samples,sr=engine.create(sentence,voice=VOICE,speed=SPEED,lang='en-us')
            duration=len(samples)/sr
            segments.append(dict(text=sentence,start=elapsed,end=elapsed+duration))
            tokens=sentence.split();weights=[max(2,len(token)) for token in tokens];position=0
            # Sentence durations are measured. Within each sentence, caption
            # positions are approximated; no word-alignment accuracy is claimed.
            for token,weight in zip(tokens,weights):
                start=elapsed+duration*position/sum(weights);position+=weight
                words.append(dict(text=token,start=start,end=elapsed+duration*position/sum(weights)))
            audio.append(samples);elapsed+=duration
            if i<len(sentences)-1:
                pause=np.zeros(round(.22*sr),dtype=np.float32);audio.append(pause);elapsed+=len(pause)/sr
        sf.write(path,np.concatenate(audio),sr,subtype='PCM_16')
        metadata.write_text(json.dumps(dict(engine='Kokoro ONNX',voice=VOICE,speed=SPEED,model_sha256=model_hash,
            sha256=digest,text=scene['speech'],segments=segments,words=words,
            timing_note='Measured sentence durations; approximate positions within each sentence.'),indent=2)+'\n')
        print(f'Generated local male narration {index+1}/{len(SCENES)}: {elapsed:.2f}s',flush=True)


if __name__=='__main__':main()
