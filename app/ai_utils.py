import os
import numpy as np
import tensorflow as tf
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
ENCODER_PATH = os.path.join(BASE_DIR, "models", "encoder.keras")
DECODER_PATH = os.path.join(BASE_DIR, "models", "decoder.keras")

# AI model settings
IMAGE_SIZE = 96
CHANNELS = 3

# 64 bits = up to 8 ASCII characters
SECRET_SIZE = 64
MAX_AI_CHARS = SECRET_SIZE // 8  # 8 characters

_encoder = None
_decoder = None


# Load encoder and decoder models
def load_ai_models():
    global _encoder, _decoder

    if _encoder is None:
        if not os.path.exists(ENCODER_PATH):
            raise FileNotFoundError(f"Encoder model not found at: {ENCODER_PATH}")
        _encoder = tf.keras.models.load_model(ENCODER_PATH)

    if _decoder is None:
        if not os.path.exists(DECODER_PATH):
            raise FileNotFoundError(f"Decoder model not found at: {DECODER_PATH}")
        _decoder = tf.keras.models.load_model(DECODER_PATH)

    return _encoder, _decoder


# Check whether the message is valid for AI mode
def is_ai_message_valid(text: str) -> bool:
    if len(text) > MAX_AI_CHARS:
        return False

    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


# Convert text into a fixed-size bit vector
def text_to_fixed_bit_vector(text: str, bit_length: int = SECRET_SIZE) -> np.ndarray:
    text_bytes = text.encode("ascii")
    bits = "".join(format(byte, "08b") for byte in text_bytes)
    bits = bits[:bit_length]
    bits = bits.ljust(bit_length, "0")
    return np.array([int(bit) for bit in bits], dtype=np.float32)


# Convert predicted bits back into text
def fixed_bit_vector_to_text(bit_vector: np.ndarray) -> str:
    bits = "".join(str(int(round(float(bit)))) for bit in bit_vector)

    chars = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i + 8]
        if len(byte) == 8:
            value = int(byte, 2)

            if value == 0:
                continue

            if 32 <= value <= 126:
                chars.append(chr(value))
            else:
                chars.append("?")

    return "".join(chars).strip()


# Load and resize image for the AI model
def preprocess_image_for_ai(image_path: str):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    original_image = Image.open(image_path).convert("RGB")
    resized_image = original_image.resize((IMAGE_SIZE, IMAGE_SIZE))
    image_array = np.array(resized_image, dtype=np.float32) / 255.0
    image_array = np.expand_dims(image_array, axis=0)

    return original_image, image_array


# Save the AI stego image exactly at model size
def save_ai_stego_image(stego_array: np.ndarray, save_path: str):
    if not save_path.lower().endswith(".png"):
        raise ValueError("AI stego image must be saved as a PNG file.")

    stego_array = np.clip(stego_array, 0.0, 1.0)
    stego_uint8 = (stego_array * 255).astype(np.uint8)

    image = Image.fromarray(stego_uint8)
    image.save(save_path)


# Embed a short message using the encoder
def ai_embed_message(input_image_path: str, secret_text: str, output_image_path: str):
    if not is_ai_message_valid(secret_text):
        raise ValueError(
            f"AI mode supports only short ASCII text up to {MAX_AI_CHARS} characters."
        )

    encoder, _ = load_ai_models()

    _, cover_array = preprocess_image_for_ai(input_image_path)
    secret_bits = text_to_fixed_bit_vector(secret_text)
    secret_bits = np.expand_dims(secret_bits, axis=0)

    stego_output = encoder.predict(
        {
            "cover_image": cover_array,
            "secret_vector": secret_bits
        },
        verbose=0
    )

    save_ai_stego_image(stego_output[0], output_image_path)


# Extract a message using the decoder
def ai_extract_message(stego_image_path: str) -> str:
    _, decoder = load_ai_models()

    _, stego_array = preprocess_image_for_ai(stego_image_path)

    raw_secret = decoder.predict(stego_array, verbose=0)[0]
    recovered_bits = (raw_secret > 0.5).astype(np.float32)
    recovered_text = fixed_bit_vector_to_text(recovered_bits)

    return recovered_text