#!/usr/bin/python3
'''Creates generated_aes.h and generated_aes.py.'''

import os
import string
import sys

FILE_BASE = 'generated_aes'
CPP_FILE = FILE_BASE + '.h'
PY_FILE = FILE_BASE + '.py'

class Error(Exception):
  pass


def get_key():
  if len(sys.argv) != 2:
    raise Error('Usage ./generate_code.py <your_aes_key>')
  key = sys.argv[1].replace('-', '')
  if len(key) != 32:
    raise Error('Invalid key length (expected 32 hex digits / 16 bytes)')
  for c in key:
    if c not in string.hexdigits:
      raise Error(f'Invalid character in provided key: {c}')

  return key


def check_existing():
  for f in (CPP_FILE, PY_FILE):
    if os.path.exists(f):
      raise Error(f'{f} exists, please rename or delete it to continue.')

cpp_header = (
    '#ifndef GENERATED_AES_H',
    '#define GENERATED_AES_H',
    '',
    '// C code, which must be 32-bit aligned and endian-reversed',
    '// for STM32 AES hardware to properly process it.',
    '__ALIGN_BEGIN static const uint8_t pKeyAES[16] __ALIGN_END = {',
)

cpp_footer = (
    '};',
    '',
    '#endif',
)


def write_lines(fout, lines):
  for line in lines:
    fout.write(line)
    fout.write('\n')


def write_cpp_file(key):
  with open(CPP_FILE, 'w', encoding='utf-8') as fout:
    write_lines(fout, cpp_header)
    for j in range(4):
      fout.write('   ')
      for i in range(4):
        idx = j * 4 + 3 - i  # reverse endianess for arm engine
        fout.write(f' 0x{key[idx*2:idx*2+2]},')
      fout.write('\n')
    write_lines(fout, cpp_footer)
  print(f'wrote {CPP_FILE}')


def write_py_file(key):
  converted_key = ''.join(f'\\x{key[i*2:i*2+2]}' for i in range(16))
  with open(PY_FILE, 'w', encoding='utf-8') as fout:
    fout.write(f'key = b\'{converted_key}\'\n')
  print(f'wrote {PY_FILE}')


def main():
  try:
    key = get_key()
    check_existing()
    write_cpp_file(key)
    write_py_file(key)
  except Error as e:
    sys.stderr.write(f'{e}\n')
    sys.exit(1)

if __name__ == '__main__':
  main()
