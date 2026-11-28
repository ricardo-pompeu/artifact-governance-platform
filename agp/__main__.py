# SPDX-License-Identifier: MIT
import json
import sys
from .core import Client, DiscoveryError, installation_check

def main():
    if sys.argv[1:] == ['--check']:
        report = installation_check()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report['status'] == 'installed' else 1
    if len(sys.argv) == 3 and sys.argv[1] == '--inspect':
        try:
            origin = Client().discover(sys.argv[2])
            print(json.dumps({key: value for key, value in vars(origin).items() if key not in ('reference','project')}, ensure_ascii=False, indent=2))
            return 0
        except DiscoveryError as error:
            print(str(error), file=sys.stderr)
            return 2
    if len(sys.argv) > 1:
        print('Uso: agp [--check | --inspect https://github.com/autor/projeto]', file=sys.stderr)
        return 2
    from .ui import Application
    return Application().run(sys.argv)

if __name__ == '__main__':
    raise SystemExit(main())
