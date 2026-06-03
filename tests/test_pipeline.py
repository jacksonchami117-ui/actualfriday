from carradar.config import Config
from carradar.pipeline import Pipeline
from carradar.sources.sample import SampleSource
from carradar.storage import Store


class CaptureNotifier:
    name = "capture"
    configured = True

    def __init__(self):
        self.sent = []

    def send(self, l, dropped, old):
        self.sent.append(l)
        return True


def _pipe(tmp_path, cfg):
    cfg.ai_photo.enabled = False          # no network/API in tests
    store = Store(str(tmp_path / "t.db"))
    cap = CaptureNotifier()
    return Pipeline(cfg, store, [cap]), cap


def test_sample_source_filters_and_alerts(tmp_path):
    cfg = Config("config.yaml")
    pipe, cap = _pipe(tmp_path, cfg)
    pipe.run_source(SampleSource())

    titles = [l.title for l in cap.sent]
    # demo-1 (Toyota) and demo-2 (Subaru) should alert
    assert any("Corolla" in t for t in titles)
    assert any("forrester" in t.lower() for t in titles)
    # BMW filtered out, parts car blocklisted
    assert not any("BMW" in t for t in titles)
    assert not any("parts" in t.lower() for t in titles)


def test_no_duplicate_alert_on_second_pass(tmp_path):
    cfg = Config("config.yaml")
    pipe, cap = _pipe(tmp_path, cfg)
    pipe.run_source(SampleSource())
    first = len(cap.sent)
    pipe.run_source(SampleSource())       # nothing new
    assert len(cap.sent) == first


def test_tags_applied(tmp_path):
    cfg = Config("config.yaml")
    pipe, cap = _pipe(tmp_path, cfg)
    pipe.run_source(SampleSource())
    corolla = next(l for l in cap.sent if "Corolla" in l.title)
    assert "HOT" in corolla.tags and "KEEN" in corolla.tags
