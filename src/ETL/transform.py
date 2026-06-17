# This module must know:
    # Read pipeline models DAO
    # Convert original information to new one
    # Return a insertion object for .\insert module

from typing import Optional
from pandas import DataFrame, read_csv
from src.Model import MODEL as Model

def start(file_content:str, model:Model) -> list:
    return []
    # with open(file_content, "r", -1, "utf-8") as f:
    file_df = read_csv(
        filepath_or_buffer=file_content,
        delimiter=";")
    
    final_object:list = []

    # Simple treatment from pandas (thxs pandas :D)
    file_df = file_df.astype(model.transpose_info.DataFrameModel.to_dict())

    for index, row in file_df.iterrows():
        if bool(model.transpose_info.use_function):
            columns = model.transpose_info.TreatFuncion(row.to_dict(), model.transpose_info.TableObject) 
        else:
            pass
    
    return final_object