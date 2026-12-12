"""Optional real pretrained-model inference. No camera is opened."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock

HAVE_CV=importlib.util.find_spec('cv2') is not None
FIXTURE=Path(__file__).resolve().parent.parent/'data'/'ai-fixtures'/'basketball1.png'


@unittest.skipUnless(HAVE_CV,'Optional requirements-ai.txt is not installed')
class InferenceTests(unittest.TestCase):
    def test_webcam_runs_yunet_on_blank_frames_and_uses_face_fallback(self):
        import numpy as np
        from gateway.ai import WebcamDetector

        detector = WebcamDetector()
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        self.assertEqual(detector.infer(frame)['count'], 0)
        faces = np.array([
            [220, 120, 130, 145] + [0] * 10 + [0.9],
            [10, 10, 20, 20] + [0] * 10 + [0.9],
        ], dtype=np.float32)
        detector.face = Mock()
        detector.face.detect.return_value = (1, faces)
        observation = detector.infer(frame)
        detector.face.setInputSize.assert_called_once_with((640, 480))
        self.assertEqual(observation['count'], 1)
        self.assertIsNone(observation['score'])

    def test_blank_frame_has_no_detections_and_returns_local_jpeg(self):
        import numpy as np
        from gateway.ai import PeopleDetector
        result=PeopleDetector().infer(np.zeros((480,640,3),dtype=np.uint8))
        self.assertEqual(result['count'],0);self.assertIsNone(result['score'])
        self.assertTrue(result['jpeg'].startswith(b'\xff\xd8'));self.assertGreater(result['inference_ms'],0)

    def test_undersized_input_is_rejected_before_native_detector(self):
        import numpy as np
        from gateway.ai import PeopleDetector
        with self.assertRaises(ValueError):PeopleDetector().infer(np.zeros((50,50,3),dtype=np.uint8))

    @unittest.skipUnless(FIXTURE.exists(),'Run tools/prepare_ai_demo.py to fetch the attributed OpenCV test fixture')
    def test_pretrained_model_detects_people_in_upstream_opencv_fixture(self):
        import cv2
        from gateway.ai import PeopleDetector
        result=PeopleDetector().infer(cv2.imread(str(FIXTURE)))
        self.assertGreaterEqual(result['count'],1);self.assertGreater(result['score'],0)


if __name__=='__main__':unittest.main()
