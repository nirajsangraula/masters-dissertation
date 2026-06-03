import os
import sys
import time
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

# Make imports work whether this file is in the project root
# or inside one subfolder.
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = THIS_DIR
if not os.path.exists(os.path.join(BASE_DIR, "app")):
    BASE_DIR = os.path.dirname(THIS_DIR)

if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from app.crypto_utils import encrypt_message, decrypt_message
from app.steg_utils import hide_text_in_image, extract_text_from_image
from app.ai_utils import (
    ai_embed_message,
    ai_extract_message,
    IMAGE_SIZE as AI_IMAGE_SIZE,
    SECRET_SIZE as AI_SECRET_SIZE,
    MAX_AI_CHARS
)

BG_BLACK = "#111111"
CARD_BLACK = "#1c1c1c"
RED = "#b30000"
RED_HOVER = "#d10000"
WHITE = "#ffffff"
GREY = "#d9d9d9"
PLACEHOLDER_GREY = "#aaaaaa"

AI_PASSWORD_PLACEHOLDER = "Not required for AI mode"

selected_original_image = ""
selected_stego_image = ""


def style_button(button):
    button.configure(
        bg=RED,
        fg=BG_BLACK,
        activebackground=RED_HOVER,
        activeforeground=WHITE,
        relief="flat",
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        font=("Arial", 11, "bold"),
        padx=12,
        pady=8
    )


def load_image_as_array(path, resize_to=None):
    image = Image.open(path).convert("RGB")
    if resize_to is not None:
        image = image.resize(resize_to)
    return np.array(image, dtype=np.float32) / 255.0


def compute_mse_psnr_ssim(original_array, stego_array):
    mse_value = float(np.mean((original_array - stego_array) ** 2))

    if mse_value == 0:
        psnr_value = float("inf")
    else:
        psnr_value = 10 * np.log10((1.0 ** 2) / mse_value)

    ssim_value = structural_similarity(
        original_array,
        stego_array,
        channel_axis=-1,
        data_range=1.0
    )

    return mse_value, psnr_value, ssim_value


def format_psnr(psnr_value):
    if np.isinf(psnr_value):
        return "inf dB"
    return f"{psnr_value:.4f} dB"


def enable_password_entry():
    password_entry.config(state="normal", show="*", fg=WHITE)
    if password_entry.get() == AI_PASSWORD_PLACEHOLDER:
        password_entry.delete(0, tk.END)


def disable_password_entry_for_ai():
    password_entry.config(state="normal", show="", fg=PLACEHOLDER_GREY)
    password_entry.delete(0, tk.END)
    password_entry.insert(0, AI_PASSWORD_PLACEHOLDER)
    password_entry.config(state="disabled")


def update_mode_ui():
    if mode_var.get() == "AI":
        disable_password_entry_for_ai()
        password_label.config(text="Password (not used in AI mode)")
        message_label.config(
            text="Embedded Secret Message (optional: used for payload and embedding-time measurement)"
        )
        help_label.config(
            text=f"AI mode compares the visual quality of the stego image with the original image.\n"
                 f"If you provide the message, the tool also measures payload and embedding time.\n"
                 f"AI extraction is shown directly; maximum AI message length is {MAX_AI_CHARS} ASCII characters."
        )
    else:
        enable_password_entry()
        password_label.config(text="Password (only needed for LSB extraction / exact embedding-time measurement)")
        message_label.config(
            text="Embedded Secret Message (optional: used for payload and embedding-time measurement)"
        )
        help_label.config(
            text="LSB mode compares image quality and can also measure payload, embedding time,\n"
                 "and extraction time. Password is only needed if you want LSB extraction results."
        )


def choose_original_image():
    global selected_original_image
    file_path = filedialog.askopenfilename(
        title="Select Original Image",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg")]
    )
    if file_path:
        selected_original_image = file_path
        original_label.config(text=f"Original Image: {file_path}")


def choose_stego_image():
    global selected_stego_image
    file_path = filedialog.askopenfilename(
        title="Select Stego Image",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg")]
    )
    if file_path:
        selected_stego_image = file_path
        stego_label.config(text=f"Stego Image: {file_path}")


def evaluate_lsb(original_path, stego_path, secret_message="", password=""):
    original = load_image_as_array(original_path)
    stego = load_image_as_array(stego_path)

    if original.shape != stego.shape:
        raise ValueError(
            f"Image sizes do not match.\nOriginal: {original.shape}\nStego: {stego.shape}"
        )

    mse_value, psnr_value, ssim_value = compute_mse_psnr_ssim(original, stego)

    results = {
        "Comparison Size": f"{original.shape[1]} x {original.shape[0]}",
        "MSE": f"{mse_value:.8f}",
        "PSNR": format_psnr(psnr_value),
        "SSIM": f"{ssim_value:.4f}",
    }

    if secret_message:
        plain_bits = len(secret_message.encode("utf-8")) * 8
        width, height = Image.open(original_path).size
        approx_payload_bpp = plain_bits / (width * height)

        results["Payload Used"] = f"{plain_bits} bits"
        results["Payload Capacity"] = f"{approx_payload_bpp:.6f} bits per pixel (bpp)"

        if password:
            encrypted_message = encrypt_message(secret_message, password)
            exact_bits = len(encrypted_message.encode("utf-8")) * 8
            exact_payload_bpp = exact_bits / (width * height)

            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
                temp_output = temp_file.name

            try:
                start_embed = time.perf_counter()
                hide_text_in_image(original_path, encrypted_message, temp_output)
                end_embed = time.perf_counter()
                results["Embedding Time"] = f"{(end_embed - start_embed):.6f} seconds"
            finally:
                if os.path.exists(temp_output):
                    os.remove(temp_output)

            results["LSB Encrypted Payload"] = f"{exact_bits} bits"
            results["LSB Encrypted Payload Capacity"] = f"{exact_payload_bpp:.6f} bits per pixel (bpp)"
        else:
            results["Embedding Time"] = "Not measured (enter password for exact LSB re-embedding)"
    else:
        results["Payload Used"] = "Not measured"
        results["Payload Capacity"] = "Not measured"
        results["Embedding Time"] = "Not measured"

    if password:
        start_extract = time.perf_counter()
        extracted_encrypted = extract_text_from_image(stego_path)
        recovered_message = decrypt_message(extracted_encrypted, password)
        end_extract = time.perf_counter()

        results["Extraction Time"] = f"{(end_extract - start_extract):.6f} seconds"
        results["Recovered Message"] = recovered_message
    else:
        results["Extraction Time"] = "Not measured (enter password for LSB extraction)"
        results["Recovered Message"] = "Not measured (enter password for LSB extraction)"

    return results


def evaluate_ai(original_path, stego_path, secret_message=""):
    original = load_image_as_array(original_path, resize_to=(AI_IMAGE_SIZE, AI_IMAGE_SIZE))
    stego = load_image_as_array(stego_path, resize_to=(AI_IMAGE_SIZE, AI_IMAGE_SIZE))

    if original.shape != stego.shape:
        raise ValueError(
            f"Image sizes do not match after resize.\nOriginal: {original.shape}\nStego: {stego.shape}"
        )

    mse_value, psnr_value, ssim_value = compute_mse_psnr_ssim(original, stego)

    results = {
        "Comparison Size": f"{AI_IMAGE_SIZE} x {AI_IMAGE_SIZE}",
        "MSE": f"{mse_value:.8f}",
        "PSNR": format_psnr(psnr_value),
        "SSIM": f"{ssim_value:.4f}",
    }

    if secret_message:
        if len(secret_message) > MAX_AI_CHARS:
            raise ValueError(
                f"AI mode supports up to {MAX_AI_CHARS} ASCII characters."
            )

        useful_bits = len(secret_message.encode("utf-8")) * 8
        useful_payload_bpp = useful_bits / (AI_IMAGE_SIZE * AI_IMAGE_SIZE)
        fixed_capacity_bpp = AI_SECRET_SIZE / (AI_IMAGE_SIZE * AI_IMAGE_SIZE)

        results["Payload Used"] = f"{useful_bits} bits"
        results["Payload Capacity"] = f"{useful_payload_bpp:.6f} bits per pixel (bpp)"
        results["AI Configured Max Capacity"] = f"{fixed_capacity_bpp:.6f} bits per pixel (bpp)"

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            temp_output = temp_file.name

        try:
            start_embed = time.perf_counter()
            ai_embed_message(original_path, secret_message, temp_output)
            end_embed = time.perf_counter()
            results["Embedding Time"] = f"{(end_embed - start_embed):.6f} seconds"
        finally:
            if os.path.exists(temp_output):
                os.remove(temp_output)
    else:
        results["Payload Used"] = "Not measured"
        results["Payload Capacity"] = "Not measured"
        results["AI Configured Max Capacity"] = f"{AI_SECRET_SIZE / (AI_IMAGE_SIZE * AI_IMAGE_SIZE):.6f} bits per pixel (bpp)"
        results["Embedding Time"] = "Not measured"

    start_extract = time.perf_counter()
    recovered_message = ai_extract_message(stego_path)
    end_extract = time.perf_counter()

    results["Extraction Time"] = f"{(end_extract - start_extract):.6f} seconds"
    results["Recovered Message"] = recovered_message

    return results


def run_evaluation():
    mode = mode_var.get()
    original_path = selected_original_image
    stego_path = selected_stego_image
    secret_message = message_entry.get().strip()
    password = password_entry.get().strip()

    if not original_path:
        messagebox.showerror("Error", "Please choose the original image.")
        return

    if not stego_path:
        messagebox.showerror("Error", "Please choose the stego image.")
        return

    try:
        if mode == "LSB":
            results = evaluate_lsb(original_path, stego_path, secret_message, password)
        else:
            results = evaluate_ai(original_path, stego_path, secret_message)

        results_text.delete("1.0", tk.END)
        results_text.insert(tk.END, f"{mode} IMAGE QUALITY EVALUATION\n")
        results_text.insert(tk.END, "-" * 52 + "\n")
        results_text.insert(tk.END, f"Original Image:\n{original_path}\n\n")
        results_text.insert(tk.END, f"Stego Image:\n{stego_path}\n\n")

        for key, value in results.items():
            results_text.insert(tk.END, f"{key}: {value}\n")

        if mode == "AI":
            results_text.insert(
                tk.END,
                f"\nNote: AI image comparison is done at the model input size ({AI_IMAGE_SIZE} x {AI_IMAGE_SIZE}).\n"
            )
        else:
            results_text.insert(
                tk.END,
                "\nNote: LSB comparison is done at the original image size.\n"
            )

    except Exception as error:
        messagebox.showerror("Error", str(error))


root = tk.Tk()
root.title("Steganography Evaluation Tool")
root.geometry("1020x860")
root.minsize(940, 780)
root.configure(bg=BG_BLACK)

title_bar = tk.Frame(root, bg=RED, height=70)
title_bar.pack(fill="x")

title_label = tk.Label(
    title_bar,
    text="Steganography Evaluation Tool",
    bg=RED,
    fg=WHITE,
    font=("Arial", 22, "bold")
)
title_label.pack(pady=16)

subtitle_label = tk.Label(
    root,
    text="Compare image quality after LSB embedding and AI embedding using the same original image.",
    bg=BG_BLACK,
    fg=GREY,
    font=("Arial", 12)
)
subtitle_label.pack(pady=(14, 10))

main_card = tk.Frame(root, bg=CARD_BLACK, padx=25, pady=25)
main_card.pack(fill="both", expand=True, padx=20, pady=20)

mode_heading = tk.Label(main_card, text="Select Mode", bg=CARD_BLACK, fg=WHITE, font=("Arial", 12, "bold"))
mode_heading.pack(anchor="w")

mode_var = tk.StringVar(value="LSB")

mode_frame = tk.Frame(main_card, bg=CARD_BLACK)
mode_frame.pack(anchor="w", pady=(6, 10))

lsb_radio = tk.Radiobutton(
    mode_frame,
    text="LSB",
    variable=mode_var,
    value="LSB",
    command=update_mode_ui,
    bg=CARD_BLACK,
    fg=WHITE,
    selectcolor=BG_BLACK,
    activebackground=CARD_BLACK,
    activeforeground=WHITE,
    font=("Arial", 11)
)
lsb_radio.pack(side="left", padx=(0, 15))

ai_radio = tk.Radiobutton(
    mode_frame,
    text="AI",
    variable=mode_var,
    value="AI",
    command=update_mode_ui,
    bg=CARD_BLACK,
    fg=WHITE,
    selectcolor=BG_BLACK,
    activebackground=CARD_BLACK,
    activeforeground=WHITE,
    font=("Arial", 11)
)
ai_radio.pack(side="left")

help_label = tk.Label(
    main_card,
    text="",
    bg=CARD_BLACK,
    fg=GREY,
    justify="left",
    font=("Arial", 10)
)
help_label.pack(anchor="w", pady=(0, 15))

choose_original_btn = tk.Button(main_card, text="Choose Original Image", command=choose_original_image, width=24, height=2)
style_button(choose_original_btn)
choose_original_btn.pack(pady=(8, 10))

original_label = tk.Label(
    main_card,
    text="No original image selected",
    bg=CARD_BLACK,
    fg=WHITE,
    wraplength=860,
    justify="left",
    font=("Arial", 11)
)
original_label.pack(pady=(0, 15))

choose_stego_btn = tk.Button(main_card, text="Choose Stego Image", command=choose_stego_image, width=24, height=2)
style_button(choose_stego_btn)
choose_stego_btn.pack(pady=(8, 10))

stego_label = tk.Label(
    main_card,
    text="No stego image selected",
    bg=CARD_BLACK,
    fg=WHITE,
    wraplength=860,
    justify="left",
    font=("Arial", 11)
)
stego_label.pack(pady=(0, 15))

message_label = tk.Label(
    main_card,
    text="Embedded Secret Message (optional: used for payload and embedding-time measurement)",
    bg=CARD_BLACK,
    fg=WHITE,
    font=("Arial", 12, "bold")
)
message_label.pack(anchor="w")

message_entry = tk.Entry(
    main_card,
    bg="#2a2a2a",
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Arial", 11)
)
message_entry.pack(fill="x", pady=(6, 15))

password_label = tk.Label(
    main_card,
    text="Password (only needed for LSB extraction / exact embedding-time measurement)",
    bg=CARD_BLACK,
    fg=WHITE,
    font=("Arial", 12, "bold")
)
password_label.pack(anchor="w")

password_entry = tk.Entry(
    main_card,
    show="*",
    bg="#2a2a2a",
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Arial", 11)
)
password_entry.pack(fill="x", pady=(6, 18))

compare_btn = tk.Button(main_card, text="Run Evaluation", command=run_evaluation, width=20, height=2)
style_button(compare_btn)
compare_btn.pack(pady=10)

results_heading = tk.Label(
    main_card,
    text="Evaluation Results",
    bg=CARD_BLACK,
    fg=WHITE,
    font=("Arial", 14, "bold")
)
results_heading.pack(anchor="w", pady=(18, 8))

results_text = tk.Text(
    main_card,
    height=18,
    width=100,
    bg="#2a2a2a",
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Arial", 11)
)
results_text.pack(fill="both", expand=True)

update_mode_ui()

root.mainloop()