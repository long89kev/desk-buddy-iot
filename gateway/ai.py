"""Optional CPU inference, explicitly started by the user. Frames remain local in RAM."""
import logging
import threading
import time
from pathlib import Path

from .core import Conflict
from .presence import MODEL, WEBCAM_MODEL

LOG = logging.getLogger(__name__)
VIDEO_SUFFIXES = {'.avi', '.mp4', '.mov', '.mkv'}
YUNET = Path(__file__).with_name('models') / 'face_detection_yunet_2023mar.onnx'


class PeopleDetector:
    model = MODEL

    def __init__(self):
        import cv2
        self.cv = cv2
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    def _detect(self, frame):
        boxes, weights = self.hog.detectMultiScale(frame, winStride=(8, 8), padding=(16, 16), scale=1.05)
        return boxes, max((float(value) for value in weights), default=None)

    def infer(self, frame):
        cv = self.cv
        if frame is None or len(frame.shape) != 3:raise ValueError('Invalid video frame')
        height, width = frame.shape[:2]
        if width < 64 or height < 128:raise ValueError('Frame must be at least 64 x 128 pixels')
        factor = min(1, 640 / max(width, height))
        resized = cv.resize(frame, (round(width * factor), round(height * factor))) if factor < 1 else frame.copy()
        if resized.shape[1] < 64 or resized.shape[0] < 128:raise ValueError('Unsupported frame aspect ratio')
        started = time.perf_counter()
        boxes, score = self._detect(resized)
        duration = (time.perf_counter() - started) * 1000
        for x, y, w, h in boxes:cv.rectangle(resized, (int(x), int(y)), (int(x+w), int(y+h)), (70, 180, 80), 2)
        ok, image = cv.imencode('.jpg', resized, [cv.IMWRITE_JPEG_QUALITY, 75])
        if not ok:raise ValueError('Cannot encode preview')
        return {'count': len(boxes), 'score': score,
                'inference_ms': duration, 'jpeg': image.tobytes()}


class WebcamDetector(PeopleDetector):
    model = WEBCAM_MODEL

    def __init__(self):
        super().__init__()
        self.face = self.cv.FaceDetectorYN.create(str(YUNET), '', (320, 320), score_threshold=0.70)

    def _detect(self, frame):
        boxes, score = super()._detect(frame)
        if len(boxes):
            return boxes, score
        self.face.setInputSize((frame.shape[1], frame.shape[0]))
        _, faces = self.face.detect(frame)
        if faces is None:
            return [], None
        # Ignore very small background faces in the desk webcam view.
        boxes = faces[(faces[:, 2] >= 32) & (faces[:, 3] >= 32), :4]
        return boxes.astype(int), None


class AIManager:
    def __init__(self, core, video_dir, detector_factory=None, capture_factory=None):
        self.core, self.video_dir = core, Path(video_dir).resolve()
        self.detector_factory, self.capture_factory = detector_factory, capture_factory
        self.lock = threading.RLock()
        self.thread = None
        self.cancel = threading.Event()
        self.preview = None

    def sources(self):
        if not self.video_dir.exists():return []
        return sorted(p.name for p in self.video_dir.iterdir() if p.is_file() and not p.is_symlink() and p.suffix.lower() in VIDEO_SUFFIXES)

    def start(self, body):
        if not isinstance(body, dict):raise ValueError('Invalid AI source')
        source = body.get('source')
        if source == 'camera':
            if set(body) != {'source', 'camera'} or type(body['camera']) is not int or not 0 <= body['camera'] <= 9:
                raise ValueError('Camera index must be 0..9')
            target, replay = body['camera'], False
        elif source == 'video':
            filename = body.get('file')
            if set(body) != {'source', 'file'} or not isinstance(filename, str) or filename not in self.sources():
                raise ValueError('Choose a video from data/videos')
            target, replay = str((self.video_dir / filename).resolve()), True
            if Path(target).parent != self.video_dir:raise ValueError('Invalid video path')
        else:raise ValueError('Source must be camera or video')
        with self.lock:
            if self.thread and self.thread.is_alive():raise Conflict('AI is already running or stopping')
            self.cancel = threading.Event()
            self.preview = None
            factory = self.detector_factory or (PeopleDetector if replay else WebcamDetector)
            self.core.ai_start(source, replay, getattr(factory, 'model', MODEL))
            self.thread = threading.Thread(target=self._run, args=(target, replay, self.cancel, factory), name='desk-buddy-ai', daemon=True)
            self.thread.start()

    def stop(self):
        with self.lock:
            self.cancel.set()
            self.preview = None
            worker = self.thread
        if worker:worker.join(timeout=3)
        with self.lock:
            if worker and self.core.presence.data['status'] not in ('disabled','stopped'):
                self.core.ai_finish('stopping' if worker.is_alive() else 'stopped')

    def tick(self):
        with self.lock:
            if self.thread and not self.thread.is_alive() and self.core.presence.data['status']=='stopping':
                self.core.ai_finish('stopped')

    def image(self):
        with self.lock:return self.preview

    def _run(self, target, replay, cancel, factory):
        capture = None
        try:
            # Inference and capture never hold the HTTP/core locks.
            detector = factory()
            if self.capture_factory:capture = self.capture_factory(target)
            else:
                import cv2
                capture = cv2.VideoCapture(target)
            if not capture.isOpened():raise ValueError('Cannot open camera or video')
            fps = float(capture.get(5))
            fps = fps if 1 <= fps <= 60 else 25
            stride = max(1, round(fps / 2))
            frame_number = 0
            next_sample = 0
            while not cancel.is_set():
                started = time.monotonic()
                ok, frame = capture.read()
                if not ok:
                    if replay:
                        with self.lock:
                            if not cancel.is_set():self.core.ai_finish('completed')
                        return
                    raise ValueError('Camera stopped providing frames')
                captured_at = time.monotonic()
                sample = frame_number % stride == 0 if replay else captured_at >= next_sample
                if sample:
                    next_sample = captured_at + 0.5
                    result = detector.infer(frame)
                    with self.lock:
                        if cancel.is_set():return
                        self.preview = result['jpeg']
                        self.core.ai_observe(result['count'], result['score'], result['inference_ms'], frame_number)
                frame_number += 1
                cancel.wait(max(0, 1 / fps - (time.monotonic() - started)))
        except Exception as exc:
            LOG.warning('AI session failed: %s', type(exc).__name__)
            with self.lock:
                if not cancel.is_set():
                    self.preview = None
                    self.core.ai_finish('error', 'AI không đọc được nguồn hình. Kiểm tra camera, video và requirements-ai.txt.')
        finally:
            if capture is not None:capture.release()
