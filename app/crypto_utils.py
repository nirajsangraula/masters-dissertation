import base64
import hashlib
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

BLOCK_SIZE = 16


def derive_key_from_password(password: str) -> bytes:
    if not password:
        raise ValueError("Password cannot be empty.")
    return hashlib.sha256(password.encode("utf-8")).digest()


def pad(data: bytes) -> bytes:
    padding_len = BLOCK_SIZE - len(data) % BLOCK_SIZE
    return data + bytes([padding_len] * padding_len)


def unpad(data: bytes) -> bytes:
    if not data:
        raise ValueError("Invalid padded data.")

    padding_len = data[-1]

    if padding_len < 1 or padding_len > BLOCK_SIZE:
        raise ValueError("Invalid padding.")

    if data[-padding_len:] != bytes([padding_len] * padding_len):
        raise ValueError("Invalid padding.")

    return data[:-padding_len]


def encrypt_message(message: str, password: str) -> str:
    if not message:
        raise ValueError("Message cannot be empty.")

    key = derive_key_from_password(password)
    iv = get_random_bytes(BLOCK_SIZE)
    cipher = AES.new(key, AES.MODE_CBC, iv)

    padded_data = pad(message.encode("utf-8"))
    ciphertext = cipher.encrypt(padded_data)

    combined = iv + ciphertext
    return base64.b64encode(combined).decode("utf-8")


def decrypt_message(encrypted_b64: str, password: str) -> str:
    if not encrypted_b64:
        raise ValueError("Encrypted text cannot be empty.")

    key = derive_key_from_password(password)
    raw = base64.b64decode(encrypted_b64)

    if len(raw) < BLOCK_SIZE:
        raise ValueError("Invalid encrypted data.")

    iv = raw[:BLOCK_SIZE]
    ciphertext = raw[BLOCK_SIZE:]

    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_plaintext = cipher.decrypt(ciphertext)
    plaintext = unpad(padded_plaintext)

    return plaintext.decode("utf-8")