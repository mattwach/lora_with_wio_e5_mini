#!/usr/bin/env python3
'''Forwards received messages to a running mosquito service'''

import datetime
import json
import os
import pathlib
import sys
import time

import paho.mqtt.client as mqtt

lib_dir = (pathlib.Path(__file__).resolve().parent / '..' / 'lib').resolve()
if str(lib_dir) not in sys.path:
  sys.path.insert(0, str(lib_dir))
import atcmdrecv  # pylint: disable=import-error,wrong-import-position

class Logger:

  def write(self, line):
    t = datetime.datetime.now().strftime('%Y/%m/%d %H:%M:%S')
    sys.stdout.write(f'{t} | {line.strip()}\n')


logger = Logger()


class FakeMQTT:

  def connect(self, host, port, timeout):
    print(f'FakeMQQT.connect: host={host}, port={port}, timeout={timeout}')

  def loop_start(self):
    print('FakeMQQT.loop_start')

  def publish(self, path, state, retain):
    print(f'FakeMQQT.publish: path={path}, state={state}, retain={retain}')

class Monitor:

  def __init__(self):
    if os.environ.get('FAKE_MQTT', ''):
      self.mqtt_client = FakeMQTT()
    else:
      self.mqtt_client = mqtt.Client()
    self.mqtt_client.connect("localhost", 1883, 60)
    self.mqtt_client.loop_start()

    self.at_recv = atcmdrecv.ATCommandReceiver()


  def start(self):
    while True:
      message = self.at_recv.listen()
      if message:
        self.process_(message)

      # avoid spamming
      time.sleep(1)

  def process_(self, message):
    # Split "GDCL 1" into ID and numeric code
    sensor_id = f'{message.sensor_type.name}{message.sensor_index}'
    sensor_state = message.state.name
    sensor_attributes = {
        'rssi': message.rssi,
        'snr': message.snr,
        'seq_number': message.seq_number,
        'battery_mv': message.battery_mv,
    }

    # Publish parsed parameters
    self.mqtt_client.publish(f"home/{sensor_id}/state", sensor_state, retain=True)
    self.mqtt_client.publish(
      f"home/{sensor_id}/attributes", json.dumps(sensor_attributes), retain=True)


def main():
  monitor = Monitor()
  monitor.start()


if __name__ == '__main__':
  main()
