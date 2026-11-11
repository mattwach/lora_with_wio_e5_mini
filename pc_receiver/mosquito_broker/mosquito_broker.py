#!/usr/bin/env python3
'''Forwards received messages to a running mosquito service'''

import pathlib
import sys

lib_dir = (pathlib.Path(__file__).resolve().parent / '..' / 'lib').resolve()
if str(lib_dir) not in sys.path:
  sys.path.insert(0, str(lib_dir))
import atcmdrecv  # pylint: disable=import-error,wrong-import-position

def main():
  while True:
    message = recv.listen()
    if message:
      print(message)


if __name__ == '__main__':
  main()
