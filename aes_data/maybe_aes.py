try:
    import generated_aes
    key = generated_aes.key
except ModuleNotFoundError:
    key = ''

