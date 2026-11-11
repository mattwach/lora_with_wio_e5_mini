'''Base helper code for communicating with a Wio-E5 mini via the serial AT interface.'''
import datetime
import enum
import os
import pathlib
import sys
import time

import serial

# import maybe_aes, which is located at ../aes_data
aes_data_dir = (pathlib.Path(__file__).resolve().parent / '..' / '..' / 'aes_data').resolve()
if str(aes_data_dir) not in sys.path:
  sys.path.insert(0, str(aes_data_dir))
import maybe_aes  # pylint: disable=import-error,wrong-import-position

cipher = None

# only require the AES package if we have a key
if maybe_aes.key:
  import Crypto.Cipher.AES  # pylint: disable=import-error,wrong-import-position
  cipher = Crypto.Cipher.AES.new(maybe_aes.key, Crypto.Cipher.AES.MODE_ECB)
  print('Using AES Decryption')
else:
  print('Using plaintext decoding (AES disabled)')

# Configuration
SERIAL_PORT = os.environ.get('SERIAL_PORT', '/dev/ttyUSB0')
BAUD_RATE = 9600
TIMEOUT = 60

# sequence numbers are expected to be incrementing, per sensor id.
# That said, packets can be lost in transmission and devices can be reset.
# This number indicates the maximum gap that is allowed between numbers.
MAX_SEQUENCE_GAP = 5

MIN_BATTERY_MV = 1800
MAX_BATTERY_MV = 3600

class Error(Exception):
  pass

class FatalError(Error):
  pass

class IncompleteLineError(Error):
  pass

class UnexpectedReplyError(Error):
  pass

class UnexpectedLineError(Error):
  pass

class ValidationError(enum.Enum):
  '''An enumeration of errors that can be identified in a malformed message.'''
  BAD_EYECATCHER = 1
  BATTERY_MV_TOO_LOW = 2
  BATTERY_MV_TOO_HIGH = 3
  MISSING_SENSOR_STATE = 4
  SEQUENCE_NUMBER_TOO_LOW = 5
  SEQUENCE_NUMBER_TOO_HIGH = 6
  UNKNOWN_SENSOR_STATE = 7
  UNKNOWN_SENSOR_TYPE = 8

class SensorType(enum.Enum):
  '''Known sensor types.  The source of truth for this enum is in sensor_defs.h'''
  UNKNOWN = 0x100
  PING = 0x00
  MOTION = 0x10

class SensorState(enum.Enum):
  '''Known SensorState values from sensor_defs.h'''
  UNUSED = 0x100
  PING = 0x00
  MOTION_STARTED = 0x01
  MOTION_HELD = 0x02

class Message:
  '''Can deseralize AT response messages into structured data.'''
  def __init__(self):
    # Is is the local time when the packet was received
    self.timestamp = None

    # These come from the LoRA protocol
    self.rssi = 0
    self.snr = 0

    # These are part of LoRAHeader, defined in sensors/lib/SensorBase/sensor_base.h
    self.sensor_id = 0
    self.seq_number = 0
    self.sensor_type = SensorType.UNKNOWN
    self.sensor_index = 0
    self.battery_mv = 0

    # not always used
    self.state = SensorState.UNUSED

  def process_rssi_and_snr(self, rssi, snr):
    '''Process an RSSI, SNR string message.'''
    self.rssi = int(rssi.replace(',', '').split(':')[1])
    self.snr = int(snr.split(':')[1])

  def process_hex_response(self, hex_response, last_seq_dict):
    '''Process a hex response.'''
    if len(hex_response) < 16:
      raise UnexpectedReplyError(f'expected >= 8 bytes of hex response length: {hex_response}')
    if hex_response[0] != '"':
      raise UnexpectedReplyError(f'expected " at start of hex message: {hex_response}')
    if hex_response[-1] != '"':
      raise UnexpectedReplyError(f'expected " at start of hex message: {hex_response}')
    hex_response = hex_response[1:-1]
    bin_response = bytes.fromhex(hex_response)

    if cipher:
      if len(hex_response) % 32 != 0:
        raise UnexpectedReplyError(
          f'When using AES, responses must be a multiple of 16 bytes: {hex_response}')
      bin_response = cipher.decrypt(bin_response)

    validation_errors = self._process_bin_response(bin_response, last_seq_dict)
    if validation_errors:
      raise UnexpectedReplyError(f'{bin_response.hex()} failed to validate: {validation_errors}')

  def _process_bin_response(self, bin_response, last_seq_dict):
    '''Returns a list of validation errors, an empty list if none found'''
    errors = []

    try:
      eyecatcher = bin_response[:2].decode()
    except UnicodeDecodeError:
      return [ValidationError.BAD_EYECATCHER]
    if eyecatcher != "WA":
      return [ValidationError.BAD_EYECATCHER]

    self.sensor_id = int(bin_response[5])
    last_seq_number = last_seq_dict.get(self.sensor_id, 0)

    self.seq_number = int.from_bytes(bin_response[2:5], byteorder='big')

    if last_seq_number and (self.seq_number > MAX_SEQUENCE_GAP):
      if self.seq_number <= last_seq_number:
        errors.append(ValidationError.SEQUENCE_NUMBER_TOO_LOW)
      elif self.seq_number > (last_seq_number + MAX_SEQUENCE_GAP):
        errors.append(ValidationError.SEQUENCE_NUMBER_TOO_HIGH)

    self.sensor_index = self.sensor_id & 0x0F

    try:
      self.sensor_type = SensorType(self.sensor_id & 0xF0)
    except ValueError:
      errors.append(ValidationError.UNKNOWN_SENSOR_TYPE)

    self.battery_mv = int.from_bytes(bin_response[6:8], byteorder='big')
    if self.battery_mv < MIN_BATTERY_MV:
      errors.append(ValidationError.BATTERY_MV_TOO_LOW)
    elif self.battery_mv > MAX_BATTERY_MV:
      errors.append(ValidationError.BATTERY_MV_TOO_HIGH)

    # later, me might need to use 'in'
    if self.sensor_type == SensorType.MOTION:
      try:
        self.state = SensorState(bin_response[8])
      except IndexError:
        errors.append(ValidationError.MISSING_SENSOR_STATE)
      except ValueError:
        errors.append(ValidationError.UNKNOWN_SENSOR_STATE)

    return errors


  def __str__(self):
    '''Returns a human-readable string representation of a message.'''
    lines = [
      f'{self.timestamp}:',
      f'    rssi: {self.rssi} snr: {self.snr}',
      f'    seq_nmber: {self.seq_number}',
      f'    sensor_type: {self.sensor_type} sensor_index: {self.sensor_index}',
      f'    battery_mv: {self.battery_mv}',
    ]

    if self.sensor_type == SensorType.MOTION:
      lines.append(f'    state: {self.state}')

    return '\n'.join(lines)

class ATCommandReceiver:
  '''Helper class for communicating with a Wio-E5 mini via its serial AT inferface.'''

  def __init__(self):
    self.last_seqence_dict = dict()
    self.serial = None  # in case the command below fails
    self.serial = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
    print(f'Connected to {SERIAL_PORT} at {BAUD_RATE} baud.\n')

    # Test communication
    self._send_at_command('AT', '+AT: OK')

    # Configure for P2P
    self._send_at_command('AT+MODE=TEST', '+MODE: TEST')
    self._send_at_command('AT+TEST=RFCFG,915.0,SF7,125,12,15,14,ON,OFF,OFF', '+TEST: RFCFG')
    self._send_at_command('AT+TEST=RXLRPKT', '+TEST: RXLRPKT')

  def __exit__(self, exc_type, exc_val, exc_tb):
    if self.serial and self.serial.is_open:
      self.serial.close()

  def listen(self):
    '''Listens up to TIMEOUT for a AT command response.

    Returns either a Message() or None in the case of a timeout or malformed
    packet.
    '''
    message = Message()
    while True:
      try:
        line = self.serial.readline()
        if not line:
          print('60 seconds passed with no data')
          return None
        elif line.endswith(b'\n'):
          if not message.timestamp:
            message.timestamp = datetime.datetime.now()
          if self._process_line(
              message,
              line.decode('utf-8', errors='ignore').strip()):
            return message
        else:
          raise IncompleteLineError(f'incomplete line received: {line}')
      except Error as e:
        print(f'{datetime.datetime.now()} ignoring packet: {e}')
        return None

  def _send_at_command(self, command, expected_reply='OK'):
    '''Sends an AT command, clears the line endings, and checks the response.'''
    full_command = f'{command}\r\n'
    print(f'Sending: {command}')
    self.serial.write(full_command.encode('utf-8'))

    # Give the Wio-E5 a moment to process
    time.sleep(0.5)

    # Read response lines
    response = ''
    while self.serial.in_waiting > 0:
      line = self.serial.readline().decode('utf-8', errors='ignore').strip()
      if line:
        print(f'  <- {line}')
        response += line

    if expected_reply not in response:
      raise FatalError(f'⚠️ Warning: Did not receive expected "{expected_reply}"')

  def _process_line(self, message, line):
    '''Process an async message from the Wio-E5.'''
    tokens = line.split()
    if (len(tokens) < 3) or (tokens[0] != '+TEST:'):
      raise UnexpectedLineError(f'[Ignoring Unknown Response]: {line}')

    if tokens[1].startswith('LEN:') and len(tokens) == 4:
      message.process_rssi_and_snr(tokens[2], tokens[3])
      return False
    elif tokens[1] == 'RX' and len(tokens) == 3:
      message.process_hex_response(tokens[2], self.last_seqence_dict)
      self.last_seqence_dict[message.sensor_id] = message.seq_number
      return True
    else:
      raise UnexpectedLineError(f'[Ignoring Unexpected Message Format]: {line}')
