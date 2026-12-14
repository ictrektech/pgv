"""Check the actual app.tar.gz, after YAML merges, before publication."""
import re
import sys
import tarfile
import yaml


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(archive):
    with tarfile.open(archive, 'r:gz') as package:
        manifest = yaml.safe_load(package.extractfile('manifest.yml'))
        compose = yaml.safe_load(package.extractfile('docker-compose.yml'))
        files = {m.name for m in package if m.isfile()}
    app = manifest['id']
    runtime = '/var/run/vos/apps/' + app
    services = compose['services']
    require(services, 'missing services')
    for name, service in services.items():
        def ensure(ok, message):
            require(ok, f'{name}: {message}')
        ensure(service.get('pull_policy') in ('missing', 'never'), 'set offline image pull policy')
        image = service['image']
        ensure('@sha256:' in image or (':' in image.split('/')[-1] and not image.endswith(':latest')),
               'pin image version')
        mounts = service.get('volumes', [])
        binds = [m for m in mounts if isinstance(m, dict) and m.get('type') == 'bind']
        transient = [m for m in binds if m['target'] == runtime]
        ensure(len(transient) == 1 and transient[0]['source'] == runtime, 'expected one matching runtime bind')
        once = service.get('restart') == 'no'
        ensure(once or service.get('restart') in ('always', 'unless-stopped'), 'missing restart policy')
        ensure(transient[0].get('bind', {}).get('create_host_path') is True,
               'runtime must be recoverable even for dependencies')
        for mount in mounts:
            source = mount.split(':', 1)[0] if isinstance(mount, str) else mount.get('source', '')
            if 'VOS_APP_STORAGE_PATH' in source or 'VOS_APP_EXPOSED_PATH' in source:
                ensure(mount in binds and mount.get('bind', {}).get('create_host_path') is False,
                       'persistent storage must not be created by Docker')
        if app != 'com.ictrek.pgv':
            continue
        match = re.fullmatch(r'ictrek-pgv(?:-(redis|viewer|migrate|provision))?-(amd|arm)', name)
        ensure(match, 'unknown PGV service')
        role, arch = match.groups()
        role = role or 'postgres'
        ensure(service.get('profiles') == [arch + '-cpu'], 'wrong profile')
        if role == 'migrate':
            ensure('pgv-storage-check:/pgv-check' in mounts, 'missing independent storage witness')
        ensure(once == (role in ('migrate', 'provision')), 'unexpected job lifecycle')
        ensure(any(m['source'] == './init' and m['target'] == '/init' and m.get('read_only') is True
                   for m in binds), 'missing read-only init scripts')
        if role != 'provision':
            ensure(service.get('entrypoint') == ['/bin/sh', '/init/storage-guard.sh', role], 'storage guard bypass')
        expected = {'postgres': {'data': '/var/lib/postgresql/data', 'config': '/etc/ictrek-pgv'},
                    'viewer': {'viewer': '/data'}, 'redis': {'redis': '/data'},
                    'migrate': {'': '/pgv-storage'}, 'provision': {}}[role]
        for key, target in expected.items():
            source = '${VOS_APP_STORAGE_PATH}' + ('/' + key if key else '')
            ensure(any(m['source'] == source and m['target'] == target for m in binds), 'storage path changed')
        if role in ('postgres', 'redis'):
            ensure(service['depends_on']['ictrek-pgv-migrate-' + arch]['condition'] == 'service_completed_successfully',
                   'must wait for storage validation')
    if app == 'com.ictrek.pgv':
        require(len(services) == 10, 'incomplete PGV profiles')
        require('init/storage-guard.sh' in files, 'missing PGV storage guard')
        require({'data','config','viewer','redis'} <= {d['path'] for d in manifest['storage']['directories']},
                'VOS must provision the storage layout')


if __name__ == '__main__':
    check(sys.argv[1])
