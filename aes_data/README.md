This project supports the optional use of AES. An effort has been made to allow
the use of AES keys without checking them into version control.

# Example usage:

    $ ./create_aes_key.py
    ed1c-450d-d743-ba69-18e4-de81-b503-fb86

This is a randomized 16-byte key that you should save away in an appropriate password
manager.

    $ ./generate_code.py ed1c-450d-d743-ba69-18e4-de81-b503-fb86

This command will create `generated_aes.h` and `generated_aes.py` from the
provided key.  These files are in `.gitignore` to surpress accidental commits
of the key.

Note, if you do not run the above steps, the system will still compile and send
unencrypted data over the air.

# Generated AES key example:

    // C code, which must be 32-bit aligned and endian-reversed
    // for STM32 AES hardware to properly process it.
    __ALIGN_BEGIN static const uint8_t pKeyAES[16] __ALIGN_END = {
        0x0d, 0x45, 0x1c, 0xed,
        0x69, 0xba, 0x43, 0xd7,
        0x81, 0xde, 0xe4, 0x18,
        0x86, 0xfb, 0x03, 0xb5,
    };


   // Python code
   key = b'\xed\x1c\x45\x0d\xd7\x43\xba\x69\x18\xe4\xde\x81\xb5\x03\xfb\x86'
   
# Using

Including `generated_aes.h` or importing `generated_aes.py` directly could
create errors if the files do not exist (because the user does not want to use
aes). Instead, include/import `maybe_aes.h` and `maybe_aes.py` which will
handle if the files exist or not gracefully.

## C example:

    #include "maybe_aes.h"

    void encrypt(uint8_t* data) {
    #ifdef HAS_GENERATED_AES
      // Add logic that uses pKeyAES
    #endif
    // if HAS_GENERATED_AES is false, this function is a NO-OP
    }

## Python example

    import maybe_aes

    if maybe_aes.key:
      # Add logic that uses maybe_aes.key

# Do you need AES?

AES will resist others from reading your data and from spoofing in fake data.
If you are implementing something like a passive outdoor temperature sensor,
there might not be much risk here. It's going to come down to a mixture of
project features and how paranoid you are.

Note that AES-EBC has the downside where the exact same source data produces
identical encrypted data.  This makes it straight forward for someone with a
little knowledge to record and replay the packet at any time.  Thus even though
they don't know what is in the packet they can make it look like your sensor
sent the data. Whether this is a real problem depends on your usecase and what
type of sanity checking your receiver does with the data (timestamp, sequence
number, etc).  If its a concern, look into using AES-CTR instead which trades
complexity/battery usage/transmit size for additional security options.

