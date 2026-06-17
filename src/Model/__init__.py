# Main imports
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
    "Integer": np.int8,
    "String":  np.str_,
    "Double":  np.double,
    "Date":    np.datetime64,
    "Long":    np.longlong,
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

    page_name: str = ""
    header_index: int = 0
    delimiters: dict = None       # row_s / col_s / row_e / col_e
    function: str = ""            # pandas treat function, stored as text

    types: dict = None            # {column name: dtype} for pandas / to_sql
    DataFrameModel: DataFrame = None
    table_name: str = ""          # destination table name for to_sql

    def __init__(self, page_xml: dict, table_name: str = "main"):
        self.table_name = table_name
        self.page_name = page_xml.get("page_name", {}).get("value", "") \
            if isinstance(page_xml.get("page_name"), dict) else page_xml.get("page_name", "")
        self.header_index = int(page_xml.get("header_index", {}).get("value", 0)) \
            if isinstance(page_xml.get("header_index"), dict) else int(page_xml.get("header_index", 0) or 0)
        self.delimiters = page_xml.get("delimiters", {})
        self.function = page_xml.get("function", {}).get("value", "") \
            if isinstance(page_xml.get("function"), dict) else page_xml.get("function", "")

        columns_xml = page_xml.get("columns", {})
        self.set_types(columns_xml)
        self.define_dataframe_model()

    # Build the column -> dtype dict (used by pandas .astype and to_sql)
    def set_types(self, columns_xml: dict):
        # Simple loop though all columns infos, mapping each to its dtype
        self.types = {
            col["final_name"]: VARTYPES[col["type"]]
            for col in _as_list(columns_xml.get("column"))
        }

    def define_dataframe_model(self):
        self.DataFrameModel = DataFrame(columns=list(self.types.keys()))
        self.DataFrameModel = self.DataFrameModel.astype(self.types)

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

    pages: list = None          # list of PAGE objects

    def __init__(self, table_name: str = "main"):
        self.table_name = table_name
        self.pages = []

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
            obj = gen_object_models(xml)
            obj.path = path
            models |= {i: [xml, obj]}
            i += 1

# Function in charge of generate the XML objects that will be used
def gen_object_models(xml: XML) -> MODEL:
    engine_info = xml.find_element(by=By.name, type_src="engine")[0][0]
    (engine, url) = create_engine_object(engine_info)

    # Set first informations
    mdl = MODEL(table_name=engine_info["table_name"]["value"])

    mdl.mdl_name = xml.find_element(by=By.name, type_src="model_name")[0][0]["value"]
    mdl.engine = engine
    mdl.url = url

    # Set second informations in model
    pages_xml = xml.find_element(by=By.name, type_src="pages")[0][0]

    # Rule 1: if unique, go straight to the single <page>; otherwise it is a list
    if _is_unique(pages_xml):
        page_entries = _as_list(pages_xml.get("page"))[:1]
    else:
        page_entries = _as_list(pages_xml.get("page"))

    for page_xml in page_entries:
        mdl.pages.append(PAGE(page_xml, table_name=engine_info["table_name"]))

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

load_models()