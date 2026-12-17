"""Compile and run real sensor and relay helpers on a PC, without any board."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRMWARE = HERE.parents[1] / 'firmware'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-compiler', action='store_true')
    args = parser.parse_args()
    compiler = shutil.which('g++') or shutil.which('clang++')
    if not compiler:
        print('SKIP: no g++/clang++ on PATH')
        return 1 if args.require_compiler else 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, flags in (('normal', []), ('light-inverted', ['-DDESK_LIGHT_BRIGHT_IS_LOW=0']),
                            ('light-disabled', ['-DDESK_LIGHT_PIN=-1'])):
            exe = Path(tmp) / f'dht22_{name}.exe'
            cmd = [compiler, '-std=c++17', '-Wall', '-Wextra', '-Werror', *flags,
                   '-I', str(HERE / 'stub'), '-I', str(FIRMWARE / 'include'),
                   str(HERE / 'test_dht22_light.cpp'), str(FIRMWARE / 'src' / 'environment_sensors.cpp'),
                   '-o', str(exe)]
            subprocess.run(cmd, check=True)
            subprocess.run([str(exe)], check=True)
        for active_high in (1, 0):
            relay_exe = Path(tmp) / f'relay_{active_high}.exe'
            subprocess.run([compiler, '-std=c++17', '-Wall', '-Wextra', '-Werror',
                            f'-DRELAY_ACTIVE_HIGH={active_high}',
                            '-I', str(HERE / 'stub'), '-I', str(FIRMWARE / 'include'),
                            str(HERE / 'test_relay.cpp'), '-o', str(relay_exe)], check=True)
            subprocess.run([str(relay_exe)], check=True)
        return 0


if __name__ == '__main__':
    sys.exit(main())
