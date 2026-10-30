'''Shared processing code.'''
import serial
import datetime
import pathlib
import sys
import time

# import maybe_aes, which is located at ../aes_data
aes_data_dir = (pathlib.Path(__file__).resolve().parent / '..' / '..' / 'aes_data').resolve()
if str(aes_data_dir) not in sys.path:
    sys.path.insert(0, str(aes_data_dir))
import maybe_aes

cipher = None

# only require the AES package if we have a key
if maybe_aes.key:
  import Crypto.Cipher.AES
  cipher = Crypto.Cipher.AES.new(maybe_aes.key, Crypto.Cipher.AES.MODE_ECB)
  print('Using AES Decryption')
else:
  print('Using plaintext decoding (AES disabled)')
    

# Configuration
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 9600
TIMEOUT = 60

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

class Message:
  def __init__(self):
    # Is is the local time when the packet was received
    self.timestamp = None

    # These come from the LoRA protocol
    self.rssi = 0
    self.snr = 0

    # These are part of LoRAHeader, defined in sensors/lib/SensorBase/sensor_base.h
    self.seq_number = 0
    self.sensor_type = 0
    self.sensor_index = 0
    self.battery_mv = 0


  def __str__(self):
    return '\n'.join((
      f'{self.timestamp}:',
      f'    rssi: {self.rssi} snr: {self.snr}',
      f'    seq_nmber: {self.seq_number}',
      '    sensor_type: 0x%02X sensor_index: %d' % (self.sensor_type, self.sensor_index),
      f'    battery_mv: {self.battery_mv}',
    ))



def _send_at_command(ser, command, expected_reply='OK'):
  '''Sends an AT command, clears the line endings, and checks the response.'''
  full_command = f'{command}\r\n'
  print(f'Sending: {command}')
  ser.write(full_command.encode('utf-8'))

  # Give the Wio-E5 a moment to process
  time.sleep(0.5)
  
  # Read response lines
  response = ''
  while ser.in_waiting > 0:
    line = ser.readline().decode('utf-8', errors='ignore').strip()
    if line:
      print(f'  <- {line}')
      response += line
          
  if expected_reply not in response:
    raise FatalError(f'⚠️ Warning: Did not receive expected "{expected_reply}"')


def init_serial():
  '''Initialize Wio-E5 mini into Lora P2P receiver mode.'''
  ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT)
  print(f'Connected to {SERIAL_PORT} at {BAUD_RATE} baud.\n')
      
  # Test communication
  _send_at_command(ser, 'AT', '+AT: OK')

  # Configure for P2P
  _send_at_command(ser, 'AT+MODE=TEST', '+MODE: TEST')
  _send_at_command(ser, 'AT+TEST=RFCFG,915.0,SF7,125,12,15,14,ON,OFF,OFF', '+TEST: RFCFG')
  _send_at_command(ser, 'AT+TEST=RXLRPKT', '+TEST: RXLRPKT')

  return ser


def _process_rssi_and_snr(message, rssi, snr):
  '''Process an RSSI, SNR string message.'''
  message.rssi = int(rssi.replace(',', '').split(':')[1])
  message.snr = int(snr.split(':')[1])



def _process_hex_response(message, hex_response):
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

  try:
    eyecatcher = bin_response[:2].decode()
  except UnicodeDecodeError as e:
    raise UnexpectedReplyError(f'bad eyecatcher: {e}')
  if eyecatcher != "WA":
    raise UnexpectedReplyError('expected WA from an eyecatcher')

  message.seq_number = int.from_bytes(bin_response[2:5])
  sensor_id = int(bin_response[5])
  message.sensor_type = sensor_id & 0xF0
  message.sensor_index = sensor_id & 0x0F
  message.battery_mv = int.from_bytes(bin_response[6:8])
  message.extra_bytes = bin_response[8:]


def _process_line(message, line):
  '''Process an async message from the Wio-E5.'''
  tokens = line.split()
  if (len(tokens) < 3) or (tokens[0] != '+TEST:'):
      raise UnexpectedLineError(f'[Ignoring Unknown Response]: {line}')

  if tokens[1].startswith('LEN:') and len(tokens) == 4:
    _process_rssi_and_snr(message, tokens[2], tokens[3])
    return False
  elif tokens[1] == 'RX' and len(tokens) == 3:
    _process_hex_response(message, tokens[2])
    return True
  else:
      raise UnexpectedLineError(f'[Ignoring Unexpected Message Format]: {line}')


def listen(ser):
  message = Message()
  while True:
    try:
      line = ser.readline()
      if not line:
        print('60 seconds passed with no data')
        return None
      elif line.endswith(b'\n'):
        if not message.timestamp:
          message.timestamp = datetime.datetime.now()
        if _process_line(
            message,
            line.decode('utf-8', errors='ignore').strip()):
          return message
      else:
        raise IncompleteLineError(f'incomplete line received: {line}')
    except Error as e:
      print(f'{datetime.datetime.now()} ignoring packet: {e}')
      return None

