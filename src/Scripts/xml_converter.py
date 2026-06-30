from typing import Optional
from os.path import exists
from src import folder_path, model_patern_name
import re

try:
    from . import By
except ImportError:
    from enum import Enum

    class By(Enum):
        name = 1
        path = 2
        attribute = 3
    
class XML:
    """
    XML class is a class that converts xml files into python dictionaries.
    It creates a dynamic way to navigate through each element inside xml.

    Navigation functions:
        > find_element: search element by Path, Name or Attribute.
        > set_element: set element value using a path.
    """

    def __init__(self, Path: str):
        if (exists(Path) and Path.split(".")[-1] == "xml") is False:
            # Replace with my error handler
            raise KeyError("Must be a valid path with file")

        content = open(Path, "r", encoding="utf-8").read()

        self.elements: dict = {}
        current_path: list[str] = []

        # removes comments before parsing, similar purpose of old comment_ flag
        content = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)

        # regex pieces to read each tag and its properties
        tag_re = re.compile(r"<\s*(/?)\s*([\w:.-]+)([^>]*?)(/?)\s*>", re.DOTALL)
        attr_re = re.compile(
            r"([\w:.-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s/>]+))"
        )

        def cast_value(value: str):
            """
            Convert xml property values to useful python types.
            Text values inside tags are not casted by default to preserve things like password 0909.
            """
            lower = value.lower()
            if lower == "true":
                return True
            if lower == "false":
                return False
            if lower in ["none", "null"]:
                return None
            if re.fullmatch(r"-?\d+", value):
                return int(value)
            if re.fullmatch(r"-?\d+\.\d+", value):
                return float(value)
            return value

        def set_path(object_, value, path: list[str]) -> dict:
            """
            Set value in current element based in its path.
            This keeps the old behavior: if the same tag appears more than once,
            it becomes a list and nested values are inserted in the latest item.
            """
            if len(path) == 0:
                return object_

            key = path[0]

            if type(object_) == list:
                if not object_:
                    object_.append({})
                object_[-1] = set_path(object_[-1], value, path)
                return object_

            if len(path) == 1:
                if key in object_:
                    object_[key] = [object_[key], value] if type(object_[key]) != list else object_[key] + [value]
                else:
                    object_[key] = value
                return object_

            if key not in object_:
                object_[key] = {}

            if type(object_[key]) == list:
                if not object_[key]:
                    object_[key].append({})
                object_[key][-1] = set_path(object_[key][-1], value, path[1:])
            else:
                object_[key] = set_path(object_[key], value, path[1:])

            return object_

        def get_props(attrs: str) -> dict:
            """
            Get all properties inside the element and return as a dict.
            Supports quoted and unquoted attributes:
                key="value", key='value', key=value
            """
            props: dict = {}
            for key, val_double, val_single, val_raw in attr_re.findall(attrs):
                val = val_double or val_single or val_raw
                props[key] = cast_value(val)
            return props

        def append_element(name: str, attrs: str):
            """
            Append the element inside the dictionary based on hierarchy.
            """
            nonlocal current_path
            element_dict = get_props(attrs)
            self.elements = set_path(self.elements, element_dict, current_path + [name])

        def append_value(value: str):
            """
            Append a pure text value in current element as "value".
            """
            nonlocal current_path
            self.elements = set_path(self.elements, value, current_path + ["value"])

        def close_path(name: str):
            """
            Close current element.
            If the xml has an unclosed leaf tag, this pops until it finds the requested closing tag.
            Example tolerated case:
                <columns><column col_id=col_1></columns>
            """
            nonlocal current_path
            while current_path and current_path[-1] != name:
                current_path = current_path[:-1]
            if current_path and current_path[-1] == name:
                current_path = current_path[:-1]

        # Main loop to check each tag and the text between tags
        pos = 0
        for m in tag_re.finditer(content):
            # text between previous tag and this one is the value of current element
            between = content[pos:m.start()].strip()
            if between and current_path:
                append_value(between)
            pos = m.end()

            closing, name, attrs, selfclose = m.groups()

            # Check if element ended
            if closing:
                close_path(name)
                continue

            # Check if is begin of element
            append_element(name, attrs)
            current_path.append(name)

            # Check if is a non-nest field element, so remove from path
            if selfclose:
                current_path = current_path[:-1]

        # Garbage Collector
        del current_path, content, pos

    def find_element(self, by: By, object=None, type_src: Optional[list | str] = []) -> Optional[str | int | list | ReferenceError]:
        """
        Find element can look for an element using two ways, by Path and by Value or Attribute.

        Parameters:
            > by: search method. Use By.name, By.path or By.attribute.
            > type_src: if by == Name/Attribute, use a string. If by == Path, use a list.
        """

        if type(type_src) == str:
            element = type_src
        elif type(type_src) == list:
            path = type_src
        else:
            return (ReferenceError("type_src must be str or list"), [])

        object = self.elements if object is None else object

        results_value_search: list = []
        results_path_search: list = []

        def parse_token(token: str):
            """
            Read path tokens like page[0].
            """
            match = re.fullmatch(r"(.+)\[(\d+)\]", token)
            if match:
                return match.group(1), int(match.group(2))
            return token, None

        def value_search(target, object_, path=None):
            """
            Depth-first search through dictionaries/lists.
            Keeps old behavior: By.name returns the element value,
            By.attribute returns the whole object where the target was found.
            """
            nonlocal results_value_search, results_path_search, by

            if path is None:
                path = []

            if type(object_) == dict:
                if target in object_:
                    to_send = object_ if by == By.attribute else object_[target]
                    results_value_search += to_send if type(object_[target]) == list else [to_send]
                    results_path_search += [path + [target]]

                for key in object_:
                    value_search(target, object_[key], path + [key])

            elif type(object_) == list:
                last = path[-1] if path else "item"
                base_path = path[:-1]
                for ind, item in enumerate(object_):
                    value_search(target, item, base_path + [f"{last}[{ind}]"])

            return False

        def path_search(path: list[str], object_):
            """
            Get value from current path.
            Supports list indexes like page[0].
            """
            if not path:
                return object_

            element, index = parse_token(path[0])

            if type(object_) == dict and element in object_:
                next_object = object_[element]
                if index is not None:
                    if type(next_object) != list or index >= len(next_object):
                        return (ReferenceError("Index not founded"), [])
                    next_object = next_object[index]
                return path_search(path[1:], next_object)

            if type(object_) == list:
                if index is None:
                    index = 0
                if index >= len(object_):
                    return (ReferenceError("Index not founded"), [])
                return path_search(path, object_[index])

            # Replace with my error handler
            return (ReferenceError("Path or last value not founded"), [])

        if by in [By.name, By.attribute]:
            value_search(element, object)
            return (results_value_search, results_path_search)

        elif by == By.path:
            return path_search(path, object)

    def set_element(self, value, path) -> object:
        """
        Set element function uses same approach as Search by Path function,
        but instead of returning value it modifies the entire element chain.

        Parameters:
            > value: new value to set.
            > path: exact location of the value.
        """

        def parse_token(token: str):
            match = re.fullmatch(r"(.+)\[(\d+)\]", token)
            if match:
                return match.group(1), int(match.group(2))
            return token, None

        def caller(value, path, object_):
            if not path:
                return value

            element, index = parse_token(path[0])

            if type(object_) == list:
                if index is None:
                    index = 0
                object_[index] = caller(value, path, object_[index])
                return object_

            if type(object_) != dict or element not in object_:
                return object_

            if index is not None:
                if type(object_[element]) != list or index >= len(object_[element]):
                    return object_

                if len(path) == 1:
                    object_[element][index] = value
                else:
                    object_[element][index] = caller(value, path[1:], object_[element][index])
                return object_

            if len(path) == 1:
                if type(object_[element]) == dict and "value" in object_[element]:
                    object_[element]["value"] = value
                else:
                    object_[element] = value
                return object_

            object_[element] = caller(value, path[1:], object_[element])
            return object_

        self.elements = caller(value, path, self.elements)
        return self.elements

def save_xml(content:str, name:str) -> bool:
    TAB = "    "
    VALUE = "value"

    voids_elements = {"column", "sheet", "engine"}
    childs_type = [list, dict]

    pat_elements = ("<%s>\n%s</%s>", "<%s/>")
    pat_attribute = " %s=\"%s\""

    def convert_xml(elements_infos:dict, parent_element="mdl", layer=0) -> str:
        def gen_tuple(elements) -> tuple:
            spot1 = []
            spot2 = []

            for key, content in elements.items():
                # Just Attributes And Values
                if type(content) == list:
                    spot1 += [key] * len(content)
                    spot2 += [info for info in content]
                else:
                    spot1 += [key]
                    spot2 += [content]
        
            return zip(spot1, spot2)

        is_value:bool = False
        is_attribute:bool = False
        is_nestfields_elements:bool = False

        str_attribute:str = ""
        str_nestfields:str = ""

        for key, info in gen_tuple(elements_infos):
            is_value = key == VALUE
            is_attribute = type(info) not in childs_type and not is_value
            is_nestfields_elements = not is_attribute and not is_value

            if is_value: str_nestfields += str(info + "\n")

            if is_attribute: str_attribute += pat_attribute % (key, info)

            if is_nestfields_elements: str_nestfields += convert_xml(info, key, layer+1)

        desloc_i = int(parent_element in voids_elements)
        tabs = TAB*layer

        format = (
            (parent_element + str_attribute, str_nestfields, parent_element),
            (parent_element + str_attribute)
        )

        return str(pat_elements[desloc_i] % format[desloc_i] + "\n")
    path_to_save = folder_path + (model_patern_name % name["value"])
    if exists(path_to_save):
        return False

    with open(path_to_save, "w", encoding="utf-8") as f:
        f.write(content)
        f.close()

    return True