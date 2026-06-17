from datetime import date
from enum import Enum
__model_structure = {
    "mdl":{
        "infos":{
            "model_name":str,
            "date_creation":date,
            "version":float
        },
        "delimiter":{
            "delimiters":{
                "value":{
                    "row_s":int,
                    "col_s":int,
                    "row_e":int,
                    "col_e":int
                }
            },
            "sheet_name":str,
            "header_index":int
        },
        "engine":{
            "motor":str,
            "use_name":str,
            "password":str,
            "host":str,
            "port":int,
            "data_base":str,
            "schema":str,
            "table_name":str
        },
        "function":str,
        "columns":{
            "column":(list, {
                "value":{
                    "col_id":str,
                    "final_name":str,
                    "type":str,
                    "nullable":bool,
                    "length":int
                }
            })
        }
    }
}
__set_work = {
    "model_name":str,
    "files_path":(list, str)
}
# Required structures for routes jsons
_structures = {
    "get_model_detail":{
        "model_name":str
    },
    "create_model":{
        "model_structure":__model_structure
    },
    "delete_model":{
        "model_name":str
    },
    "edit_model":{
        "model_structure":__model_structure
    },
    "set_work":{
        "content":__set_work
    },
    "set_state":int
}

class By(Enum):
    name = 1
    path = 2
    attribute = 3