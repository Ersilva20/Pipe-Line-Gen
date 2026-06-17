from os.path import expanduser,join,exists
from os import mkdir as set_folder, environ

folder_path = join(expanduser("~user").replace("user", environ.get("USERNAME")), "Models")
model_patern_name = "\\%s.mdl.xml"

def Setup_folders():
    if not exists(folder_path):
        set_folder(folder_path)