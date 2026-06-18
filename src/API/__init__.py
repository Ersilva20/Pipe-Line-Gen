from typing import Optional
import flask
from flask_pyjwt import AuthManager

from src.Env import getenv
from src.Scripts.json_checker import Json_check

import __main__

class API(flask.Flask):
    def __init__(self, import_name, static_url_path = None, static_folder = "static", static_host = None, host_matching = False, subdomain_matching = False, template_folder = "templates", instance_path = None, instance_relative_config = False, root_path = None):
        super().__init__(import_name, static_url_path, static_folder, static_host, host_matching, subdomain_matching, template_folder, instance_path, instance_relative_config, root_path)

        @self.route("/")
        def main():
            return [str(p) for p in self.url_map.iter_rules()][2:]

main_api = API(__main__.__name__)