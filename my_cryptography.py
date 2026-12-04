from cryptography.fernet import Fernet,InvalidToken
import os

def log_pin_decypt(PWD):
    try:
        return Fernet(os.environ.get('LOGIN_KEY').encode()).decrypt(PWD.encode()).decode()
    except InvalidToken:
        return ''
def log_pin_encrypt(PWD):
    try:
        return Fernet(os.environ.get('LOGIN_KEY').encode()).encrypt(PWD.encode()).decode()
    except InvalidToken:
        return ''
def admin_log_pass():
    try:
        return os.environ.get('ADMIN_PASS')
    except InvalidToken:
        return ''
def universal_admin_log_pass():
    return os.environ.get('UNIVERSAL_ADMIN_PASS')
def report_data_decrypt(data):
    try:
        return Fernet(os.environ.get('REPORT_KEY').encode()).decrypt(data.encode()).decode()
    except InvalidToken:
        return ''
def report_data_encrypt(data):
    return Fernet(os.environ.get('REPORT_KEY').encode()).encrypt(data.encode()).decode()
    # no error handling due to previous functions already handling the error and returning empty string if decryption fails