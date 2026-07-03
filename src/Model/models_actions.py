from . import load_models, models
from src.Scripts.xml_converter import XML, save_xml
from src.Config import mdl_patern_path
from os import remove as rm 
from src.ETL import queue, state

# Get all models
def get_all_models() -> dict:
    load_models()
    from . import models
    return [mdl[0].elements for mdl in models.values()]

# Get models json
def get_model_infos(mdl_id):
    return get_all_models()[mdl_id]
    
# Create model
def create_model(model_to_crete:dict):
    mdl = XML
    save_xml(mdl.dict_to_xml(elements_infos=model_to_crete), mdl_patern_path)
    load_models()
    return get_model_infos(model_to_crete(
        model_to_crete["mdl"]["infos"]["model_name"]
    ))

# Edit a model
def edit_model(new_model:dict):
    delete_model(new_model["mdl"]["infos"]["model_name"])
    create_model(new_model)
    return get_all_models(new_model["mdl"]["infos"]["model_name"]), 200

# Delete a model
def delete_model(model_name:str):
    rm("%s\\%s.mdl.xml" % (mdl_patern_path, model_name))
    return "done!", 200

# Set work load
def define_workload(workload:dict):
    queue.append(workload)
    return queue, 200

# Set state
def set_state(new_state):
    state = new_state
    return state, 200