from dotenv import load_dotenv, set_key, find_dotenv
from os import getenv, environ

dotenv_path = find_dotenv()
load_dotenv(dotenv_path)

def change_env(value, key):
    environ[key] = str(value)
    set_key(dotenv_path, key, str(value))

    load_dotenv(dotenv_path)