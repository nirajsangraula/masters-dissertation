import os
import numpy as np
from PIL import Image
from tensorflow.keras import layers
from tensorflow.keras.models import Model
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping

# Fixed input size used by the AI model
IMAGE_SIZE = 96
CHANNELS = 3

# 64 bits = up to 8 ASCII characters
SECRET_SIZE = 64

# Training settings
BATCH_SIZE = 8
EPOCHS = 50

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
TRAINING_DIR = os.path.join(BASE_DIR, "training_images")
MODEL_DIR = os.path.join(BASE_DIR, "models")

os.makedirs(MODEL_DIR, exist_ok=True)


# Load training images and normalize them
def load_images_from_folder(folder_path):
    images = []
    allowed_extensions = (".png", ".jpg", ".jpeg")

    for filename in os.listdir(folder_path):
        if filename.lower().endswith(allowed_extensions):
            file_path = os.path.join(folder_path, filename)

            try:
                image = Image.open(file_path).convert("RGB")
                image = image.resize((IMAGE_SIZE, IMAGE_SIZE))
                image_array = np.array(image, dtype=np.float32) / 255.0
                images.append(image_array)
            except Exception as error:
                print(f"Skipping {filename}: {error}")

    return np.array(images, dtype=np.float32)


# Generate random secret vectors
def generate_secret_vectors(num_samples):
    return np.random.randint(0, 2, size=(num_samples, SECRET_SIZE)).astype(np.float32)


# Encoder: cover image + secret vector -> stego image
def build_encoder():
    cover_input = layers.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, CHANNELS), name="cover_image")
    secret_input = layers.Input(shape=(SECRET_SIZE,), name="secret_vector")

    secret_map = layers.Dense(IMAGE_SIZE * IMAGE_SIZE, activation="relu")(secret_input)
    secret_map = layers.Reshape((IMAGE_SIZE, IMAGE_SIZE, 1))(secret_map)

    x = layers.Concatenate()([cover_input, secret_map])
    x = layers.Conv2D(64, 3, padding="same", activation="relu")(x)
    x = layers.Conv2D(64, 3, padding="same", activation="relu")(x)
    x = layers.Conv2D(32, 3, padding="same", activation="relu")(x)
    x = layers.Conv2D(16, 3, padding="same", activation="relu")(x)

    stego_output = layers.Conv2D(
        3,
        1,
        padding="same",
        activation="sigmoid",
        name="stego_image"
    )(x)

    return Model(inputs=[cover_input, secret_input], outputs=stego_output, name="encoder")


# Decoder: stego image -> recovered secret vector
def build_decoder():
    stego_input = layers.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, CHANNELS), name="stego_image_input")

    x = layers.Conv2D(64, 3, padding="same", activation="relu")(stego_input)
    x = layers.Conv2D(32, 3, padding="same", activation="relu")(x)
    x = layers.Flatten()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dense(128, activation="relu")(x)

    secret_output = layers.Dense(
        SECRET_SIZE,
        activation="sigmoid",
        name="recovered_secret"
    )(x)

    return Model(inputs=stego_input, outputs=secret_output, name="decoder")


# Full training model
def build_full_model():
    encoder = build_encoder()
    decoder = build_decoder()

    cover_input = layers.Input(shape=(IMAGE_SIZE, IMAGE_SIZE, CHANNELS), name="cover_image")
    secret_input = layers.Input(shape=(SECRET_SIZE,), name="secret_vector")

    stego_output = encoder([cover_input, secret_input])
    recovered_secret = decoder(stego_output)

    full_model = Model(
        inputs=[cover_input, secret_input],
        outputs=[stego_output, recovered_secret],
        name="steg_system"
    )

    full_model.compile(
        optimizer="adam",
        loss=["mse", "binary_crossentropy"],
        loss_weights=[1.0, 10.0],
        metrics=[None, "accuracy"]
    )

    return full_model, encoder, decoder


def main():
    if not os.path.exists(TRAINING_DIR):
        print(f"Training folder not found: {TRAINING_DIR}")
        return

    print("Loading training images...")
    images = load_images_from_folder(TRAINING_DIR)

    if len(images) == 0:
        print("No valid images found in training_images folder.")
        return

    print(f"Loaded {len(images)} images.")

    secrets = generate_secret_vectors(len(images))

    print("Building model...")
    full_model, encoder, decoder = build_full_model()
    full_model.summary()

    best_full_model_path = os.path.join(MODEL_DIR, "best_steg_system.keras")
    final_full_model_path = os.path.join(MODEL_DIR, "steg_system_final.keras")
    encoder_path = os.path.join(MODEL_DIR, "encoder.keras")
    decoder_path = os.path.join(MODEL_DIR, "decoder.keras")

    checkpoint = ModelCheckpoint(
        filepath=best_full_model_path,
        monitor="val_decoder_accuracy",
        mode="max",
        save_best_only=True,
        verbose=1
    )

    early_stop = EarlyStopping(
        monitor="val_decoder_accuracy",
        mode="max",
        patience=10,
        restore_best_weights=True,
        verbose=1
    )

    print("Training started...")
    full_model.fit(
        x=[images, secrets],
        y=[images, secrets],
        batch_size=BATCH_SIZE,
        epochs=EPOCHS,
        validation_split=0.2,
        callbacks=[checkpoint, early_stop],
        verbose=1
    )

    full_model.save(final_full_model_path)
    encoder.save(encoder_path)
    decoder.save(decoder_path)

    print("\nTraining finished.")
    print(f"Best full model saved to: {best_full_model_path}")
    print(f"Final full model saved to: {final_full_model_path}")
    print(f"Encoder saved to: {encoder_path}")
    print(f"Decoder saved to: {decoder_path}")


if __name__ == "__main__":
    main()