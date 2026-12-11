import io
from pathlib import Path
from storage_backend import ImageStorage

def test_local_storage_saves_upload_and_returns_route(tmp_path):
    storage=ImageStorage(tmp_path)
    class Upload:
        def save(self,path): Path(path).write_bytes(b'hello')
    result=storage.save('sample.png',Upload(),'image/png')
    assert result=='/uploads/sample.png'
    assert (tmp_path/'sample.png').read_bytes()==b'hello'
    assert storage.health()['backend']=='local'

def test_local_storage_health(tmp_path):
    assert ImageStorage(tmp_path).health()=={'backend':'local','configured':True}
