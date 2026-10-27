#!/usr/bin/env python3

import serial
import datetime
import pathlib
import sys
import time

# import maybe_aes, which is located at ../aes_data
aes_data_dir = (pathlib.Path(__file__).resolve().parent / '..' / 'aes_data').resolve()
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
TIMEOUT = 2  # Seconds to wait for AT responses

class Error(Exception):
  pass

class FatalError(Error):
  pass

class UnexpectedReplyError(Error):
  pass

class UnexpectedLineError(Error):
  pass

class Message:
  def __init__(self):
    self.rssi = 0
    self.snr = 0
    self.battery_mv = 0
    self.seq_number = 0;
    self.command = 0;
    self.message = ''
    self.timestamp = None

  def __str__(self):
    return f'message: {self.message}, time: {self.timestamp} seq_num: {self.seq_number} command: {self.command} battery_mv: {self.battery_mv} rssi: {self.rssi}, snr: {self.snr}' 


def send_at_command(ser, command, expected_reply='OK'):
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
  send_at_command(ser, 'AT', '+AT: OK')

  # Configure for P2P
  send_at_command(ser, 'AT+MODE=TEST', '+MODE: TEST')
  send_at_command(ser, 'AT+TEST=RFCFG,915.0,SF7,125,12,15,14,ON,OFF,OFF', '+TEST: RFCFG')
  send_at_command(ser, 'AT+TEST=RXLRPKT', '+TEST: RXLRPKT')

  return ser


def process_rssi_and_snr(message, rssi, snr):
  '''Process an RSSI, SNR string message.'''
  message.rssi = int(rssi.replace(',', '').split(':')[1])
  message.snr = int(snr.split(':')[1])



def process_hex_response(message, hex_response):
  '''Process a hex response.'''
  if len(hex_response) != 34:
    raise UnexpectedReplyError(f'expected 34 bytes of hex response length: {hex_response}')
  if hex_response[0] != '"':
    raise UnexpectedReplyError(f'expected " at start of hex message: {hex_response}')
  if hex_response[-1] != '"':
    raise UnexpectedReplyError(f'expected " at start of hex message: {hex_response}')
  hex_response = hex_response[1:-1]
  bin_response = bytes.fromhex(hex_response)

  if cipher:
    bin_response = cipher.decrypt(bin_response)

  try:
    eyecatcher = bin_response[:2].decode()
  except UnicodeDecodeError as e:
    raise UnexpectedReplyError(f'bad eyecatcher: {e}')
  if eyecatcher != "WA":
    raise UnexpectedReplyError('expected WA from an eyecatcher')

  message.battery_mv = int.from_bytes(bin_response[2:4])
  message.seq_number = int.from_bytes(bin_response[4:7])
  message.command = int.from_bytes(bin_response[7:8])
  message.message = bin_response[8:].decode().strip('\x00')
  message.timestamp = datetime.datetime.now()


def process_line(message, line):
  '''Process an async message from the Wio-E5.'''
  tokens = line.split()
  if (len(tokens) < 3) or (tokens[0] != '+TEST:'):
      raise UnexpectedLineError(f'[Ignoring Unknown Response]: {line}')

  if tokens[1].startswith('LEN:') and len(tokens) == 4:
    process_rssi_and_snr(message, tokens[2], tokens[3])
  elif tokens[1] == 'RX' and len(tokens) == 3:
    process_hex_response(message, tokens[2])
  else:
      raise UnexpectedLineError(f'[Ignoring Unexpected Message Format]: {line}')


def main():
  try:
    ser = init_serial()
    print('Listening for packets... Press Ctrl+C to exit.\n' + '='*50)
  except serial.SerialException as e:
    print(f'Serial Error: Is the device plugged in or open in minicom? {e}')
    sys.exit(1)

  message = Message()

  while True:
    try:
      if ser.in_waiting > 0:
        process_line(
            message,
            ser.readline().decode('utf-8', errors='ignore').strip()
        )
        if message.message:
          print(message)
          message = Message()
    except Error as e:
      print(f'{datetime.datetime.now()} ignoring packet: {e}')
    except KeyboardInterrupt:
      print('Exiting script.')
      break
    except Exception as e:
      print(f'Unhandled exception: {e}')
      break

  if 'ser' in locals() and ser.is_open:
    ser.close()
    print('Serial port closed.')


if __name__ == '__main__':
    main()

