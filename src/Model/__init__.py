# Main imports
from typing import Optional

from sqlalchemy import Engine, create_engine

# Support imports
from pandas import DataFrame
from os import listdir
from src.Scripts import By
import numpy as np

# Env imports
from src import folder_path
from src.Scripts.xml_converter import XML
from src.Env import getenv, change_env
from src.Config import mdl_patern_path

# Other imports
from datetime import datetime

# Defines a relation between my names standard and pandas/numpy dtypes
VARTYPES = {
    "int":     int,
    "str":     str,
    "double":  float,
    "date":    "datetime64[ns]",
    "long":    int,
}

def _as_list(value) -> list:
    """One-or-many rule: a single element is a dict, several become a list."""
    if value is None:
        return []
    return value if type(value) == list else [value]

class PAGE:
    """
    A PAGE holds everything needed to read and treat one sheet/csv/xml source:
    its delimiters, header index, the treat function text, a types dict mapping
    each column to its dtype, and an empty typed DataFrame matching those columns.
    """
    pg_name:Optional[str | int]
    """page name or id for xml and excel files"""
    class Delimiter:
        """Set all table delimiters to avoid columns and rows"""
        row_s:int = 0
        row_e:int = 0
        col_s:int = 0
        col_e:int = 0
        hd_index:int = 0 

    class TB_STRUCTURE:
        """how each column in the table must be"""
        column_association = {}
        df:DataFrame

    function:object = None
    structure:TB_STRUCTURE = None

    def __init__(self, pages:list):
        self.delimiter = self.Delimiter()
        self.pg_name = pages["page_name"]["value"] if "page_name" in pages else "page_main"
        self.delimiter.hd_index = pages["header_index"]["value"]
        for k, v in pages["delimiters"].items():
            setattr(self.delimiter, k, v)

        # ADAPT FOR MULTIPLE PAGES
        cols_nm = []
        cols_tp = []
        self.structure = self.TB_STRUCTURE()

        for col in pages["columns"]["column"]:
            cols_nm.append(col["final_name"])
            cols_tp.append(VARTYPES[col["type"]])
            self.structure.column_association[col["col_id"]] = col["final_name"]
        
        self.structure.df = DataFrame(columns=cols_nm).astype(dict(zip(cols_nm, cols_tp)))

        namespace = {}
        exec(pages["function"]["value"], namespace)
        self.function = namespace["custom_converter"]

class MODEL:
    """
    MODEL class is in charge of transcribing XML informations into a single
    object: the database engine and the list of pages, each page holding its
    own columns, delimiters and treat function.
    """

    mdl_name: str = ""
    url: str = ""               # Save the url to connect with Database
    engine: Engine = None       # Contains the main connection engine for SQLALchemy
    path: str = ""              # Contains the file path
    xml_mdl:XML = None            # Contains the xml version of this model

    pages: Optional[list[PAGE] | PAGE] = None    # list of PAGE objects

    def __init__(self, table_name: str = "main"):
        self.table_name = table_name

def _is_unique(pages_xml: dict) -> bool:
    """Rule 1: <pages unique=...> decides single-page vs. multi-page."""
    return str(pages_xml.get("unique", "")).lower() == "true"

models: dict = {}

# Function responsable with load all models including XML and OBJ Models (which will be used)
def load_models():
    global models
    models = {}
    i = 0

    if not listdir(folder_path):
        return

    for file in listdir(folder_path):
        parts = file.split(".")
        if parts[-1] == "xml" and len(parts) >= 2 and parts[-2] == "mdl":
            path = folder_path + "\\" + file
            # Generate all xml objects
            xml = XML(path)
            # Generate based in xml all models
            obj = gen_object_models(xml, path)
            obj.path = path
            models[i] = [xml, obj]
            i += 1

    pass

# Function in charge of generate the XML objects that will be used
def gen_object_models(xml: XML, path:str) -> MODEL:
    engine_info = xml.find_element(by=By.name, type_src="engine")[0][0]

    # Set first informations
    mdl = MODEL(table_name=engine_info["table_name"]["value"])
    mdl.path = path

    mdl.mdl_name = xml.find_element(by=By.name, type_src="model_name")[0][0]["value"]

    # Define the engine and the url connection
    (mdl.engine, mdl.url) = create_engine_object(engine_info)
    
    pages = xml.find_element(by=By.name, type_src="pages")[0][0]
    if type(pages) == dict: mdl.pages = PAGE(pages=pages) 
    elif type(pages) == list: mdl.pages = [PAGE(page=page) for page in pages]

    mdl.xml_mdl = xml

    return mdl

# Just generate the engine and return it shelf and the url
def create_engine_object(infos: dict) -> tuple[Engine, str]:
    # Check if have the information, otherwise, it'll search in env file
    info_database = infos["data_base"]["value"] if infos.get("data_base", "")["value"] != "" else getenv("database")
    info_password = infos["password"]["value"]  if infos.get("password", "")["value"]  != "" else getenv("password")
    info_host     = infos["host"]["value"]      if infos.get("host", "")["value"]      != "" else getenv("host")
    info_port     = infos["port"]["value"]      if infos.get("port", "")["value"]      != "" else getenv("port")
    info_username = infos["use_name"]["value"]  if infos.get("use_name", "")["value"]  != "" else getenv("user")

    global url_patern
    new_url = url_patern % (info_username, info_password, info_host, info_port, info_database)
    return (create_engine(new_url), new_url)

# Create the standart version of a DAO to send as a reference model creation
def make_model_patern():
    patern_xml = XML(mdl_patern_path)

    # Set name for xml
    (value, path) = patern_xml.find_element(by=By.name, type_src="model_name")
    value[0]["value"] += str(getenv("index_serial_name")).zfill(2)
    change_env(int(getenv("index_serial_name")), "index_serial_name")
    patern_xml.set_element(value[0]["value"], path[0])

    # Set date creation as today
    (value, path) = patern_xml.find_element(by=By.name, type_src="date_creation")
    patern_xml.set_element(datetime.today().strftime("%d/%m/%Y"), path[0])

    return patern_xml.elements

url_patern = getenv("url_patern")