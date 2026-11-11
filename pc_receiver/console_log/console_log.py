#!/usr/bin/env python3
'''Logs received messages to the console.'''

import pathlib
import sys

lib_dir = (pathlib.Path(__file__).resolve().parent / '..' / 'lib').resolve()
if str(lib_dir) not in sys.path:
  sys.path.insert(0, str(lib_dir))
import atcmdrecv  # pylint: disable=import-error,wrong-import-position

def hash_message(message):
  """Convert a message into a hash."""
  return f'{message.sensor_id};{message.state.name}'

class MessageDict:
  def __init__(self):
    self.message_dict = dict()

  def add(self, message):
    self.message_dict[hash_message(message)] = message

  def dump(self):
    last_id = None
    parts = []
    keys = sorted(self.message_dict.keys())
    for key in keys:
      message = self.message_dict[key]
      if message.sensor_id != last_id:
        last_id = message.sensor_id
        if parts:
          print(' '.join(parts))
        parts = [f'{message.sensor_type.name}[{message.sensor_index}]:']
      timestr = message.timestamp.strftime("%y%m%d.%H%M%S")
      parts.append(f'{timestr}:{message.state.name}')

    if parts:
      print(' '.join(parts))


def main():
  recv = atcmdrecv.ATCommandReceiver()
  print('Listening for packets... Press Ctrl+C to exit.\n' + '='*50)
  message_dict = MessageDict()

  while True:
    message = recv.listen()
    if message:
      print(message)
      message_dict.add(message)
      message_dict.dump()


if __name__ == '__main__':
  main()
