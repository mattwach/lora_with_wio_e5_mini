#!/usr/bin/env python3
import pathlib
import sys

lib_dir = (pathlib.Path(__file__).resolve().parent / '..' / 'lib').resolve()
if str(lib_dir) not in sys.path:
    sys.path.insert(0, str(lib_dir))
import recvbase

def main():
  ser = recvbase.init_serial()
  print('Listening for packets... Press Ctrl+C to exit.\n' + '='*50)

  while True:
    message = recv_base.listen(ser)
    if message:
      print(message)

  if 'ser' in locals() and ser.is_open:
    ser.close()
    print('Serial port closed.')


if __name__ == '__main__':
    main()

