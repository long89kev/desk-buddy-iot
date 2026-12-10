"""Temporal interpretation of ML observations. A failed/stale camera never means absence."""
import math
import uuid

MODEL = 'opencv-hog-svm-inria-64x128'
WEBCAM_MODEL = 'opencv-hog-svm+yunet-2023mar'
FRESH_SECONDS = 3


class PresenceState:
    def __init__(self, clock, record, sample_sink):
        self.clock, self.record, self.sample_sink = clock, record, sample_sink
        self.policy = {'confirm_samples': 3, 'away_after_s': 30, 'auto_off': False}
        self.data = {'status': 'disabled', 'source': None, 'replay': False, 'model': MODEL,
                     'session': None, 'presence': None, 'count': None, 'svm_score': None,
                     'inference_ms': None, 'last_seen': None, 'frame': None,
                     'absence_s': 0, 'away': False, 'error': None}
        self.candidate = None
        self.candidate_count = 0
        self.absent_since = None

    def configure(self, body):
        if not isinstance(body, dict) or not body or set(body) - set(self.policy):
            raise ValueError('Invalid AI policy')
        for key, value in body.items():
            if key == 'auto_off':
                if type(value) is not bool:raise ValueError('auto_off must be boolean')
            elif type(value) is not int or not (1 <= value <= 20 if key == 'confirm_samples' else 5 <= value <= 3600):
                raise ValueError('Invalid AI policy range')
        self.policy.update(body)
        # Start a new observation window whenever policy changes.
        self._unknown()

    def _event(self, kind):
        self.record(kind, {k: self.data[k] for k in ('session', 'source', 'replay', 'model', 'presence', 'absence_s', 'frame')})

    def _unknown(self):
        self.data.update(presence=None, absence_s=0, away=False)
        self.candidate = None
        self.candidate_count = 0
        self.absent_since = None

    def start(self, source, replay, model=MODEL):
        self._unknown()
        self.data.update(status='starting', source=source, replay=replay, model=model, session=str(uuid.uuid4()),
                         last_seen=None, count=None, svm_score=None, inference_ms=None, frame=None, error=None)
        self._event('ai_started')

    def finish(self, status='stopped', error=None):
        self._unknown()
        self.data.update(status=status, error=error)
        self._event('ai_error' if status == 'error' else 'ai_completed' if status == 'completed' else 'ai_stopped')

    def expire(self):
        seen = self.data['last_seen']
        if seen is not None and self.clock() - seen >= FRESH_SECONDS and self.data['status'] == 'running':
            self._unknown()
            self.data.update(status='stale', count=None, svm_score=None)
            self._event('ai_stale')

    def observe(self, count, score, inference_ms, frame):
        if type(count) is not int or not 0 <= count <= 10000 or type(frame) is not int or frame < 0:
            raise ValueError('Invalid AI observation')
        if score is not None and (type(score) not in (int, float) or not math.isfinite(score)):
            raise ValueError('Invalid SVM margin')
        if type(inference_ms) not in (int, float) or not math.isfinite(inference_ms) or inference_ms < 0:
            raise ValueError('Invalid inference duration')
        if self.data['status'] not in ('starting', 'running', 'stale'):return False
        self.expire()
        now = self.clock()
        self.data.update(status='running', last_seen=now, count=count, svm_score=score,
                         inference_ms=round(inference_ms, 2), frame=frame)
        present = count > 0
        if present == self.candidate:self.candidate_count += 1
        else:self.candidate, self.candidate_count = present, 1
        if present and self.data['presence'] is False:
            # A positive observation immediately cancels an absence action window.
            self.data.update(presence=None, absence_s=0, away=False)
            self.absent_since = None
        if self.candidate_count >= self.policy['confirm_samples'] and self.data['presence'] is not present:
            self.data['presence'] = present
            self.absent_since = None if present else now
            self.data.update(absence_s=0, away=False)
            self._event('ai_present' if present else 'ai_absent')
        if self.data['presence'] is False:
            self.data['absence_s'] = round(max(0, now - self.absent_since), 1)
            if self.data['absence_s'] >= self.policy['away_after_s'] and not self.data['away']:
                self.data['away'] = True
                self._event('ai_away')
        self.sample_sink(self.telemetry())
        return True

    def telemetry(self):
        fresh = self.data['status'] == 'running' and self.data['last_seen'] is not None and self.clock() - self.data['last_seen'] < FRESH_SECONDS
        result = {'ai_online': fresh, 'ai_status': self.data['status'], 'ai_model': self.data['model'],
                  'ai_replay': self.data['replay'], 'ai_simulated': False,
                  'ai_source': self.data['source'] or 'none', 'ai_away_threshold_s': self.policy['away_after_s']}
        if fresh:
            result.update(ai_frame_ts_ms=int(self.data['last_seen'] * 1000), ai_count=self.data['count'],
                          ai_inference_ms=self.data['inference_ms'])
            if self.data['svm_score'] is not None:result['ai_svm_score'] = self.data['svm_score']
            if self.data['presence'] is not None:
                result.update(ai_presence=self.data['presence'], ai_absence_s=self.data['absence_s'], ai_away=self.data['away'])
        return result

    def snapshot(self):
        self.expire()
        return {**self.data, 'policy': dict(self.policy), 'telemetry': self.telemetry()}
