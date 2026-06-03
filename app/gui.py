import tkinter as tk
from tkinter import filedialog, messagebox

from app.crypto_utils import encrypt_message, decrypt_message
from app.steg_utils import hide_text_in_image, extract_text_from_image
from app.ai_utils import ai_embed_message, ai_extract_message, is_ai_message_valid, MAX_AI_CHARS
from app.auth_utils import register_user, verify_user

selected_cover_image = ""
selected_stego_image = ""

BG_BLACK = "#111111"
CARD_BLACK = "#1c1c1c"
RED = "#b30000"
RED_HOVER = "#d10000"
WHITE = "#ffffff"
GREY = "#d9d9d9"
PLACEHOLDER_GREY = "#aaaaaa"

AI_PASSWORD_PLACEHOLDER = "Not required for AI mode"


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


def style_label(label, size=11, bold=False):
    label.configure(
        bg=CARD_BLACK,
        fg=WHITE,
        font=("Arial", size, "bold" if bold else "normal")
    )


# Enable password field for LSB mode
def enable_embed_password():
    password_entry.config(state="normal", show="*", fg=WHITE)
    if password_entry.get() == AI_PASSWORD_PLACEHOLDER:
        password_entry.delete(0, tk.END)


# Disable password field for AI mode
def disable_embed_password_for_ai():
    password_entry.config(state="normal", show="", fg=PLACEHOLDER_GREY)
    password_entry.delete(0, tk.END)
    password_entry.insert(0, AI_PASSWORD_PLACEHOLDER)
    password_entry.config(state="disabled")


def enable_extract_password():
    extract_password_entry.config(state="normal", show="*", fg=WHITE)
    if extract_password_entry.get() == AI_PASSWORD_PLACEHOLDER:
        extract_password_entry.delete(0, tk.END)


def disable_extract_password_for_ai():
    extract_password_entry.config(state="normal", show="", fg=PLACEHOLDER_GREY)
    extract_password_entry.delete(0, tk.END)
    extract_password_entry.insert(0, AI_PASSWORD_PLACEHOLDER)
    extract_password_entry.config(state="disabled")


# Choose cover image
def choose_cover_image():
    global selected_cover_image
    file_path = filedialog.askopenfilename(
        title="Select Cover Image",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg")]
    )
    if file_path:
        selected_cover_image = file_path
        cover_label.config(text=f"Cover Image: {file_path}")


# Choose stego image
def choose_stego_image():
    global selected_stego_image
    file_path = filedialog.askopenfilename(
        title="Select Stego Image",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg")]
    )
    if file_path:
        selected_stego_image = file_path
        stego_label.config(text=f"Stego Image: {file_path}")


# AES + LSB embedding
def embed_message_lsb():
    enable_embed_password()

    message = message_text.get("1.0", tk.END).strip()
    password = password_entry.get().strip()

    if not selected_cover_image:
        messagebox.showerror("Error", "Please select a cover image.")
        return

    if not message:
        messagebox.showerror("Error", "Please enter a secret message.")
        return

    if not password:
        messagebox.showerror("Error", "Please enter a password.")
        return

    output_path = filedialog.asksaveasfilename(
        title="Save LSB Stego Image",
        defaultextension=".png",
        filetypes=[("PNG Images", "*.png")]
    )

    if not output_path:
        return

    try:
        encrypted = encrypt_message(message, password)
        hide_text_in_image(selected_cover_image, encrypted, output_path)
        messagebox.showinfo("Success", f"LSB embedding completed.\nSaved as:\n{output_path}")
    except Exception as error:
        messagebox.showerror("Error", str(error))


# AES + LSB extraction
def extract_message_lsb():
    enable_extract_password()

    password = extract_password_entry.get().strip()

    if not selected_stego_image:
        messagebox.showerror("Error", "Please select a stego image.")
        return

    if not password:
        messagebox.showerror("Error", "Please enter the password for extraction.")
        return

    try:
        extracted_encrypted = extract_text_from_image(selected_stego_image)
        decrypted = decrypt_message(extracted_encrypted, password)

        extracted_output.delete("1.0", tk.END)
        extracted_output.insert(tk.END, decrypted)

        messagebox.showinfo("Success", "LSB extraction and decryption completed.")
    except Exception as error:
        messagebox.showerror("Error", str(error))


# AI embedding
def embed_message_ai():
    disable_embed_password_for_ai()

    message = message_text.get("1.0", tk.END).strip()

    if not selected_cover_image:
        messagebox.showerror("Error", "Please select a cover image.")
        return

    if not message:
        messagebox.showerror("Error", "Please enter a secret message.")
        return

    if not is_ai_message_valid(message):
        messagebox.showerror(
            "Error",
            f"AI mode currently supports short ASCII text only.\n\n"
            f"Maximum length: {MAX_AI_CHARS} characters\n"
            f"Examples: hello, niraj, abc123, test1234"
        )
        return

    output_path = filedialog.asksaveasfilename(
        title="Save AI Stego Image",
        defaultextension=".png",
        filetypes=[("PNG Images", "*.png")]
    )

    if not output_path:
        return

    try:
        ai_embed_message(selected_cover_image, message, output_path)
        messagebox.showinfo(
            "Success",
            f"AI embedding completed.\n\nSaved as:\n{output_path}\n\n"
            f"AI mode currently supports up to {MAX_AI_CHARS} ASCII characters."
        )
    except Exception as error:
        messagebox.showerror("Error", str(error))


# AI extraction
def extract_message_ai():
    disable_extract_password_for_ai()

    if not selected_stego_image:
        messagebox.showerror("Error", "Please select a stego image.")
        return

    try:
        recovered = ai_extract_message(selected_stego_image)

        extracted_output.delete("1.0", tk.END)

        if recovered and recovered.strip():
            extracted_output.insert(tk.END, recovered)
            messagebox.showinfo(
                "Success",
                "AI extraction completed.\n\n"
                f"AI mode currently supports up to {MAX_AI_CHARS} ASCII characters."
            )
        else:
            extracted_output.insert(tk.END, "[No readable AI text recovered]")
            messagebox.showwarning(
                "Extraction Warning",
                "AI extraction ran, but no readable message was recovered."
            )

    except Exception as error:
        messagebox.showerror("Error", str(error))


def logout_user():
    global root
    confirm = messagebox.askyesno("Logout", "Do you want to log out and return to the login page?")
    if confirm:
        root.destroy()
        open_login_window()


def build_main_app():
    global root
    global cover_label, stego_label, message_text, password_entry, extract_password_entry, extracted_output

    root = tk.Tk()
    root.title("Secure Steganography System")
    root.geometry("1280x900")
    root.minsize(1000, 750)
    root.configure(bg=BG_BLACK)
    root.resizable(True, True)

    title_bar = tk.Frame(root, bg=RED, height=70)
    title_bar.pack(fill="x")

    title_label = tk.Label(
        title_bar,
        text="Secure Steganography System",
        bg=RED,
        fg=WHITE,
        font=("Arial", 22, "bold")
    )
    title_label.pack(side="left", padx=20, pady=16)

    logout_btn = tk.Button(
        title_bar,
        text="Logout",
        command=logout_user,
        width=10,
        height=1,
        bg=WHITE,
        fg=BG_BLACK,
        activebackground="#f0f0f0",
        activeforeground=BG_BLACK,
        relief="flat",
        bd=0,
        highlightthickness=0,
        font=("Arial", 10, "bold")
    )
    logout_btn.pack(side="right", padx=20, pady=16)

    subtitle = tk.Label(
        root,
        text="Stable Mode: AES + LSB    |    Experimental Mode: AI Steganography",
        bg=BG_BLACK,
        fg=GREY,
        font=("Arial", 12)
    )
    subtitle.pack(pady=(12, 6))

    content = tk.Frame(root, bg=BG_BLACK)
    content.pack(fill="both", expand=True, padx=20, pady=20)

    left_panel = tk.Frame(content, bg=CARD_BLACK, bd=0)
    right_panel = tk.Frame(content, bg=CARD_BLACK, bd=0)

    left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
    right_panel.pack(side="right", fill="both", expand=True, padx=(10, 0))

    left_title = tk.Label(left_panel, text="Embed Message", bg=CARD_BLACK, fg=WHITE, font=("Arial", 16, "bold"))
    left_title.pack(pady=(20, 10))

    choose_cover_btn = tk.Button(left_panel, text="Choose Cover Image", command=choose_cover_image, width=24, height=2)
    style_button(choose_cover_btn)
    choose_cover_btn.pack(pady=8)

    cover_label = tk.Label(left_panel, text="No cover image selected", wraplength=500, justify="left")
    style_label(cover_label, size=10)
    cover_label.pack(pady=8)

    msg_label = tk.Label(left_panel, text="Secret Message")
    style_label(msg_label, size=12, bold=True)
    msg_label.pack(anchor="w", padx=20, pady=(10, 5))

    message_text = tk.Text(
        left_panel,
        height=10,
        width=55,
        bg="#2a2a2a",
        fg=WHITE,
        insertbackground=WHITE,
        relief="flat",
        font=("Arial", 11)
    )
    message_text.pack(padx=20, pady=5, fill="x")

    pwd_label = tk.Label(left_panel, text="Password (for AES + LSB mode)")
    style_label(pwd_label, size=12, bold=True)
    pwd_label.pack(anchor="w", padx=20, pady=(12, 5))

    password_entry = tk.Entry(
        left_panel,
        show="*",
        bg="#2a2a2a",
        fg=WHITE,
        insertbackground=WHITE,
        relief="flat",
        font=("Arial", 11)
    )
    password_entry.pack(padx=20, pady=5, fill="x")

    embed_btn_frame = tk.Frame(left_panel, bg=CARD_BLACK)
    embed_btn_frame.pack(pady=20)

    embed_lsb_btn = tk.Button(embed_btn_frame, text="Encrypt + Embed with LSB", command=embed_message_lsb, width=24, height=2)
    style_button(embed_lsb_btn)
    embed_lsb_btn.grid(row=0, column=0, padx=10)

    embed_ai_btn = tk.Button(embed_btn_frame, text="Embed with AI", command=embed_message_ai, width=18, height=2)
    style_button(embed_ai_btn)
    embed_ai_btn.grid(row=0, column=1, padx=10)

    right_title = tk.Label(right_panel, text="Extract Message", bg=CARD_BLACK, fg=WHITE, font=("Arial", 16, "bold"))
    right_title.pack(pady=(20, 10))

    choose_stego_btn = tk.Button(right_panel, text="Choose Stego Image", command=choose_stego_image, width=24, height=2)
    style_button(choose_stego_btn)
    choose_stego_btn.pack(pady=8)

    stego_label = tk.Label(right_panel, text="No stego image selected", wraplength=500, justify="left")
    style_label(stego_label, size=10)
    stego_label.pack(pady=8)

    extract_pwd_label = tk.Label(right_panel, text="Password (for AES + LSB mode)")
    style_label(extract_pwd_label, size=12, bold=True)
    extract_pwd_label.pack(anchor="w", padx=20, pady=(12, 5))

    extract_password_entry = tk.Entry(
        right_panel,
        show="*",
        bg="#2a2a2a",
        fg=WHITE,
        insertbackground=WHITE,
        relief="flat",
        font=("Arial", 11)
    )
    extract_password_entry.pack(padx=20, pady=5, fill="x")

    extract_btn_frame = tk.Frame(right_panel, bg=CARD_BLACK)
    extract_btn_frame.pack(pady=20)

    extract_lsb_btn = tk.Button(extract_btn_frame, text="Extract + Decrypt with LSB", command=extract_message_lsb, width=24, height=2)
    style_button(extract_lsb_btn)
    extract_lsb_btn.grid(row=0, column=0, padx=10)

    extract_ai_btn = tk.Button(extract_btn_frame, text="Extract with AI", command=extract_message_ai, width=18, height=2)
    style_button(extract_ai_btn)
    extract_ai_btn.grid(row=0, column=1, padx=10)

    output_label = tk.Label(right_panel, text="Recovered Message")
    style_label(output_label, size=12, bold=True)
    output_label.pack(anchor="w", padx=20, pady=(10, 5))

    extracted_output = tk.Text(
        right_panel,
        height=15,
        width=55,
        bg="#2a2a2a",
        fg=WHITE,
        insertbackground=WHITE,
        relief="flat",
        font=("Arial", 11)
    )
    extracted_output.pack(padx=20, pady=5, fill="both", expand=True)

    return root


def open_login_window():
    login_window = tk.Tk()
    login_window.title("Login - Secure Steganography System")
    login_window.geometry("520x460")
    login_window.configure(bg=BG_BLACK)
    login_window.resizable(False, False)

    card = tk.Frame(login_window, bg=CARD_BLACK, padx=30, pady=30)
    card.place(relx=0.5, rely=0.5, anchor="center")

    title = tk.Label(card, text="Secure App Access", bg=CARD_BLACK, fg=WHITE, font=("Arial", 18, "bold"))
    title.pack(pady=(0, 20))

    mode_label = tk.Label(card, text="Login or create a new user", bg=CARD_BLACK, fg=GREY, font=("Arial", 11))
    mode_label.pack(pady=(0, 15))

    username_label = tk.Label(card, text="Username", bg=CARD_BLACK, fg=WHITE, font=("Arial", 11, "bold"))
    username_label.pack(anchor="w")
    username_entry = tk.Entry(card, bg="#2a2a2a", fg=WHITE, insertbackground=WHITE, relief="flat", font=("Arial", 11), width=30)
    username_entry.pack(pady=(5, 12))

    password_label = tk.Label(card, text="Password", bg=CARD_BLACK, fg=WHITE, font=("Arial", 11, "bold"))
    password_label.pack(anchor="w")
    password_entry_login = tk.Entry(card, show="*", bg="#2a2a2a", fg=WHITE, insertbackground=WHITE, relief="flat", font=("Arial", 11), width=30)
    password_entry_login.pack(pady=(5, 18))

    def login_user():
        username = username_entry.get().strip()
        password = password_entry_login.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "Please enter both username and password.")
            return

        if verify_user(username, password):
            messagebox.showinfo("Success", "Login successful.")
            login_window.destroy()
            main_root = build_main_app()
            main_root.mainloop()
        else:
            messagebox.showerror("Error", "Invalid username or password.")

    def create_user():
        username = username_entry.get().strip()
        password = password_entry_login.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "Please enter both username and password.")
            return

        if register_user(username, password):
            messagebox.showinfo("Success", "New user created successfully.")
        else:
            messagebox.showerror("Error", "Username already exists. Please choose another username.")

    button_frame = tk.Frame(card, bg=CARD_BLACK)
    button_frame.pack(pady=10)

    login_btn = tk.Button(button_frame, text="Login", command=login_user, width=14, height=2)
    style_button(login_btn)
    login_btn.grid(row=0, column=0, padx=8)

    create_btn = tk.Button(button_frame, text="Create New User", command=create_user, width=16, height=2)
    style_button(create_btn)
    create_btn.grid(row=0, column=1, padx=8)

    login_window.mainloop()