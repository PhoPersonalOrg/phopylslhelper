"""VideoMetadataParser PyAV path on a synthetic variable-frame-rate MKV."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

av = pytest.importorskip("av")

from phopylslhelper.file_metadata_caching.video_metadata import VideoMetadataParser


def _write_vfr_mkv(path: Path, w: int = 160, h: int = 120) -> None:
    container = av.open(str(path), mode="w")
    stream = container.add_stream("mpeg4", rate=4)
    stream.width, stream.height, stream.pix_fmt = w, h, "yuv420p"
    stream.codec_context.time_base = Fraction(1, 1000)
    stream.time_base = Fraction(1, 1000)
    for t in [0.0, 0.25, 0.5, 30.0, 30.25, 60.0]:
        img = np.full((h, w, 3), int(t) % 255, dtype=np.uint8)
        frame = av.VideoFrame.from_ndarray(img, format="bgr24")
        frame.pts = int(round(t * 1000))
        frame.time_base = Fraction(1, 1000)
        for packet in stream.encode(frame):
            container.mux(packet)
        ## END for packet in stream.encode(frame)...

    ## END for t in [0.0, 0.25, 0.5, 30.0, 30.25, 60.0]...

    for packet in stream.encode():
        container.mux(packet)
    ## END for packet in stream.encode()...

    container.close()


def test_extract_video_metadata_prefers_pyav(tmp_path: Path):
    path = tmp_path / "2026-06-22_18-56-18_mon0.mkv"
    _write_vfr_mkv(path)
    meta = VideoMetadataParser.extract_video_metadata(path)
    assert meta is not None
    assert meta["video_codec"] == "mpeg4"
    assert meta["video_duration"] == pytest.approx(60.0, abs=1.0)
    assert (meta["video_width"], meta["video_height"]) == (160, 120)


def test_unreadable_video_returns_none_and_warns(tmp_path: Path, caplog):
    bad = tmp_path / "2026-06-22_18-56-18_mon0.mkv"
    bad.write_bytes(b"not a video")
    with caplog.at_level("WARNING"):
        assert VideoMetadataParser.extract_video_metadata(bad) is None
    assert any("Skipping video" in r.message for r in caplog.records)


def test_ddagrab_filename_parses():
    from datetime import datetime
    assert VideoMetadataParser.extract_datetime_from_filename("2026-06-22_18-56-18_mon0.mkv") == datetime(2026, 6, 22, 18, 56, 18)
