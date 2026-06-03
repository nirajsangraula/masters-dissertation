import os
import hashlib

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
LOGIN_FILE = os.path.join(BASE_DIR, "login_info.txt")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_login_file_exists():
    if not os.path.exists(LOGIN_FILE):
        with open(LOGIN_FILE, "w", encoding="utf-8") as file:
            file.write("")


def read_all_users():
    ensure_login_file_exists()
    users = []

    with open(LOGIN_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file if line.strip()]

    current_user = {}
    for line in lines:
        if line == "---":
            if current_user:
                users.append(current_user)
                current_user = {}
        elif "=" in line:
            key, value = line.split("=", 1)
            current_user[key] = value

    if current_user:
        users.append(current_user)

    return users


def username_exists(username: str) -> bool:
    users = read_all_users()
    for user in users:
        if user.get("username") == username:
            return True
    return False


def register_user(username: str, password: str) -> bool:
    ensure_login_file_exists()

    if username_exists(username):
        return False

    masked_password = "*" * len(password)
    password_hash = hash_password(password)

    with open(LOGIN_FILE, "a", encoding="utf-8") as file:
        file.write(f"username={username}\n")
        file.write(f"masked_password={masked_password}\n")
        file.write(f"password_hash={password_hash}\n")
        file.write("---\n")

    return True


def verify_user(username: str, password: str) -> bool:
    users = read_all_users()
    password_hash = hash_password(password)

    for user in users:
        if user.get("username") == username and user.get("password_hash") == password_hash:
            return True

    return False