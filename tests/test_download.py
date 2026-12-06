import io
import pytest
from src.optisupply.download import download, REQUIRED

def test_requires_acceptance(tmp_path):
    with pytest.raises(ValueError):
        download(tmp_path)

def test_download_manifest(tmp_path):
    def opener(url, timeout):
        name = url.rsplit('/', 1)[-1]
        return io.BytesIO((','.join(sorted(REQUIRED[name]))+'\n').encode())
    assert set(download(tmp_path, True, opener)) == set(REQUIRED)
    assert (tmp_path/'manifest.json').exists()

def test_failure_cleans_partial(tmp_path):
    def opener(url, timeout):
        raise OSError('network unavailable')
    with pytest.raises(OSError):
        download(tmp_path, True, opener)
    assert not list(tmp_path.glob('*.part'))
