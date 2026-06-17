from flask import request
from functools import wraps
from typing import Any
from . import _structures

def validate_json(data: Any, model: Any) -> bool:
    # A bare type: data must be an instance of it.
    if isinstance(model, type):
        return isinstance(data, model)

    # A tuple (container_type, element_spec):
    # data must be the container, and every element must satisfy element_spec.
    if isinstance(model, tuple):
        container_type, element_spec = model
        if not isinstance(data, container_type):
            return False
        return all(validate_json(item, element_spec) for item in data)

    # A dict: data must be a dict carrying every key, each matching its spec.
    if isinstance(model, dict):
        if not isinstance(data, dict):
            return False
        for key, expected in model.items():
            if key not in data:
                return False
            if not validate_json(data[key], expected):
                return False
        return True

    return False

def Json_check(function):
    """
    Decorator to validate the JSON body expected by each route.
    The expected structure is selected using the route function name.
    """
    @wraps(function)
    def decorate(**kwargs):
        expected_structure = _structures.get(function.__name__)

        if expected_structure is None:
            kwargs["result"] = False
            kwargs["error"] = f"No JSON structure registered for route: {function.__name__}"
            return function(**kwargs)

        body = request.get_json(silent=True)
        kwargs["result"] = validate_json(body, expected_structure)

        return function(**kwargs)

    return decorate