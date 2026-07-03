# Main imports
from flask_pyjwt import require_token
from flask import Blueprint, request

# Local imports
from . import main_api
from src.Scripts.json_checker import Json_check
import __main__
from src.Model.models_actions import *

models_blueprint = Blueprint("models", __main__.__name__)

# Get models
@models_blueprint.route("/get_models", methods=["GET"])
def get_model(**kwargs):
    return get_all_models()

# Get model detail
@models_blueprint.route("/get_model_detail", methods=["POST"])
@Json_check
def get_model_detail(**kwargs):
    if not kwargs["result"]: return
    return get_model_infos(request.get_json()["mdl_id"])

# Create model
@models_blueprint.route("/create_model", methods=["POST"])
@Json_check
def create_model(**kwargs):
    if not kwargs["result"]: return
    return create_model(request.get_json()["model_structure"])

# Delete model
@models_blueprint.route("/delete_model", methods=["POST"])
@Json_check
def delete_model(**kwargs):
    if not kwargs["result"]: return
    return delete_model(request.get_json()["model_name"])

# Edit model
@models_blueprint.route("/edit_model", methods=["POST"])
@Json_check
def edit_model(**kwargs):
    if not kwargs["result"]: return
    return edit_model(request.get_json()["model_structure"])

# Set_work
@models_blueprint.route("/set_work", methods=["POST"])
@Json_check
def set_work(**kwargs):
    if not kwargs["result"]: return
    return define_workload(request.get_json()["content"])

# State (Run, Pause, Cancel)
@models_blueprint.route("/set_state", methods=["POST"])
@Json_check
def set_state(**kwargs):
    if not request.get_json()["result"]: return

main_api.register_blueprint(models_blueprint)