from __future__ import annotations

import getpass
import os
import sys


def main() -> None:
    tokenstore = os.path.expanduser(os.getenv('GARMIN_TOKENSTORE', '~/.garth'))

    try:
        from garminconnect import Garmin
    except ImportError as exc:  # pragma: no cover - runtime dependency check
        raise RuntimeError('garminconnect package is not installed.') from exc

    print(f'[garmin-auth] Token store: {tokenstore}')

    username = input('Garmin email: ').strip()
    if not username:
        print('[garmin-auth] Email is required.', file=sys.stderr)
        sys.exit(1)

    password = getpass.getpass('Garmin password: ')
    if not password:
        print('[garmin-auth] Password is required.', file=sys.stderr)
        sys.exit(1)

    client = Garmin(username, password)
    client.login()
    client.garth.dump(tokenstore)

    print('[garmin-auth] Login successful and token store saved.')
    print('[garmin-auth] You can now use GARMIN_CONNECTOR=garmin_connect without plain credentials.')


if __name__ == '__main__':
    main()
