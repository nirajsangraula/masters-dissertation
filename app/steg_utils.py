from PIL import Image

DELIMITER = "####END####"


def text_to_bits(text: str) -> str:
    return ''.join(format(ord(char), '08b') for char in text)


def bits_to_text(bits: str) -> str:
    chars = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i + 8]
        if len(byte) == 8:
            chars.append(chr(int(byte, 2)))
    return ''.join(chars)


def get_image_capacity(image: Image.Image) -> int:
    width, height = image.size
    return width * height * 3


def hide_text_in_image(input_image_path: str, secret_text: str, output_image_path: str) -> None:
    image = Image.open(input_image_path).convert("RGB")
    pixels = list(image.getdata())

    full_text = secret_text + DELIMITER
    bit_stream = text_to_bits(full_text)

    capacity = get_image_capacity(image)
    if len(bit_stream) > capacity:
        raise ValueError(
            f"Message too large for this image. Need {len(bit_stream)} bits, but only {capacity} available."
        )

    new_pixels = []
    bit_index = 0

    for pixel in pixels:
        r, g, b = pixel
        new_channels = []

        for channel in (r, g, b):
            if bit_index < len(bit_stream):
                new_channel = (channel & ~1) | int(bit_stream[bit_index])
                bit_index += 1
            else:
                new_channel = channel
            new_channels.append(new_channel)

        new_pixels.append(tuple(new_channels))

    stego_image = Image.new("RGB", image.size)
    stego_image.putdata(new_pixels)
    stego_image.save(output_image_path)


def extract_text_from_image(stego_image_path: str) -> str:
    image = Image.open(stego_image_path).convert("RGB")
    pixels = list(image.getdata())

    bits = ""
    extracted_text = ""

    for pixel in pixels:
        for channel in pixel:
            bits += str(channel & 1)

            if len(bits) >= 8:
                byte = bits[:8]
                bits = bits[8:]
                extracted_text += chr(int(byte, 2))

                if extracted_text.endswith(DELIMITER):
                    return extracted_text[:-len(DELIMITER)]

    raise ValueError("No hidden message found or delimiter missing.")