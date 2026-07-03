from src.API import main_api, models_routes
from src.Model import load_models

load_models()
main_api.run()