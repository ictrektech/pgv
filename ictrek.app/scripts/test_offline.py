"""Regression checks for the release gate, no Docker daemon or secrets required."""
import io
from pathlib import Path
import re
import tarfile
import tempfile
import unittest

from check_offline import check

SOURCE = Path(__file__).resolve().parents[1] / 'src'


class OfflineContract(unittest.TestCase):
    def check_compose(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'app.tar.gz'
            with tarfile.open(path, 'w:gz') as out:
                for filename in ('manifest.yml', 'init/storage-guard.sh'):
                    out.add(SOURCE / filename, arcname=filename)
                data = re.sub(r'\$\{\w+_IMAGE\}', 'example.invalid/test:1', text).encode()
                entry = tarfile.TarInfo('docker-compose.yml')
                entry.size = len(data)
                out.addfile(entry, io.BytesIO(data))
            check(path)

    def test_both_profiles_and_negative_cases(self):
        source = (SOURCE / 'docker-compose.yml').read_text()
        self.check_compose(source)
        for old, new in (
            ('pull_policy: missing', 'pull_policy: always'),
            ('create_host_path: true', 'create_host_path: false'),
            ('target: /pgv-storage', 'target: /wrong'),
            ('target: /data\n      bind: {create_host_path: false}',
             'target: /data\n      bind: {create_host_path: true}'),
            ('storage-guard.sh', 'bypass.sh'),
            ('condition: service_completed_successfully', 'condition: service_started'),
            ('pgv-storage-check:/pgv-check', 'unused:/pgv-check'),
            ('profiles: ["amd-cpu"]', 'profiles: ["arm-cpu"]'),
        ):
            with self.subTest(case=old):
                self.assertIn(old, source)
                with self.assertRaises(ValueError):
                    self.check_compose(source.replace(old, new, 1))


if __name__ == '__main__':
    unittest.main()
