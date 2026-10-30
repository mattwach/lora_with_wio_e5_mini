#!/usr/bin/python3
'''Dumps a randomly-generated ARS key to stdout.'''

import secrets

def main():
  print('-'.join(secrets.token_hex(2) for _ in range(8)))

if __name__ == '__main__':
  main()
