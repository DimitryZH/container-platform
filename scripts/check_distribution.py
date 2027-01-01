"""Check release archive metadata/resources and write hashes for exact bytes."""
import argparse
import hashlib
from pathlib import Path
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser


def check(directory):
    root = Path(__file__).resolve().parents[1]
    version = tomllib.loads((root / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    directory = Path(directory)
    wheels = list(directory.glob('container_platform-*.whl'))
    sources = list(directory.glob('container_platform-*.tar.gz'))
    if len(wheels) != 1 or len(sources) != 1:
        raise RuntimeError('Require exactly one wheel and one source distribution.')
    resources = [(p, 'container_platform/schemas/' + p.name, 'schemas/' + p.name)
                 for p in (root / 'schemas').glob('*.json')]
    resources += [(p, 'container_platform/profiles/' + p.name, 'src/container_platform/profiles/' + p.name)
                  for p in (root / 'src/container_platform/profiles').glob('*.json')]
    resources.append((root / 'schemas/__init__.py', 'container_platform/schemas/__init__.py', 'schemas/__init__.py'))
    modules = list((root / 'src/container_platform').rglob('*.py'))
    with zipfile.ZipFile(wheels[0]) as wheel, tarfile.open(sources[0]) as source:
        prefix = f'container_platform-{version}/'
        metadata = BytesParser().parsebytes(wheel.read(f'container_platform-{version}.dist-info/METADATA'))
        source_metadata = BytesParser().parsebytes(source.extractfile(prefix + 'PKG-INFO').read())
        for record in (metadata, source_metadata):
            if record['Version'] != version or record['Name'] != 'container-platform':
                raise RuntimeError('Distribution identity mismatch.')
        for path, wheel_name, source_name in resources:
            if wheel.read(wheel_name) != path.read_bytes() or source.extractfile(prefix + source_name).read() != path.read_bytes():
                raise RuntimeError(f'Resource mismatch: {path.name}')
        for path in modules:
            relative = path.relative_to(root / 'src').as_posix()
            if wheel.read(relative) != path.read_bytes() or source.extractfile(prefix + 'src/' + relative).read() != path.read_bytes():
                raise RuntimeError(f'Module mismatch: {path.name}')
        for name in ('README.md', 'pyproject.toml'):
            if source.extractfile(prefix + name).read() != (root / name).read_bytes():
                raise RuntimeError(f'Source metadata mismatch: {name}')
    hashes = ''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in [wheels[0], sources[0]])
    (directory / 'SHA256SUMS').write_text(hashes, encoding='utf-8')
    print(f'Version {version}; {len(modules)} modules; {len(resources)} resources verified in both distributions.')
    print(hashes, end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', required=True)
    check(parser.parse_args().directory)
