"""Create an attributed replay fixture; no camera, cloud or relay access."""
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
SOURCE='https://raw.githubusercontent.com/opencv/opencv/4.12.0/samples/data/basketball1.png'
SHA256='ba06f6701f7260998b430c39b6557f775497e6ce7b1a74f0b7ea6af371bf54a6'


def main():
    import cv2
    import numpy as np
    from gateway.ai import PeopleDetector
    fixtures=ROOT/'data'/'ai-fixtures';videos=ROOT/'data'/'videos';evidence=ROOT/'data'/'ai-evidence'
    for directory in (fixtures,videos,evidence):directory.mkdir(parents=True,exist_ok=True)
    image_path=fixtures/'basketball1.png'
    if not image_path.exists():
        with urllib.request.urlopen(SOURCE,timeout=30) as response:raw=response.read()
        if hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError('Upstream fixture checksum changed')
        image_path.write_bytes(raw)
    if hashlib.sha256(image_path.read_bytes()).hexdigest()!=SHA256:raise ValueError('Fixture checksum mismatch')
    people=cv2.resize(cv2.imread(str(image_path)),(640,480));blank=np.zeros_like(people)
    output=videos/'deskbuddy-demo.avi'
    writer=cv2.VideoWriter(str(output),cv2.VideoWriter_fourcc(*'MJPG'),8,(640,480))
    if not writer.isOpened():raise RuntimeError('Cannot create MJPEG demo')
    try:
        for image,seconds in ((people,5),(blank,8),(people,5)):
            for _ in range(seconds*8):writer.write(image)
    finally:writer.release()
    detector=PeopleDetector();results={}
    for name,image in (('people',people),('blank',blank)):
        result=detector.infer(image);result.pop('jpeg');results[name]=result
    report={'source':SOURCE,'source_sha256':SHA256,'model':'OpenCV HOG + pretrained SVM',
            'opencv':cv2.__version__,'replay':True,'note':'Constructed diagnostic sequence, not a live desk observation.',
            'video':output.name,'duration_s':18,'segments':[{'people':True,'seconds':5},{'people':False,'seconds':8},{'people':True,'seconds':5}],
            'actual_inference':results}
    (evidence/'demo-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
