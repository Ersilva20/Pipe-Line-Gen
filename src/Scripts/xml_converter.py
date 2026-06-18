from typing import Optional
from os.path import exists
from . import By
import re

class XML:
    """
    XML class is a class that convert xml files into python dictionaries, it basically creates a dinamic way to navigate easilly though each
    element inside xml. It also offer some basics funcions navigation to search and set information on xml. They are: \n 
        > find_element: It can search element in xml using back-propation and deaph-breath-search to return by Path, value and attributes.
        > set_element: Also set element using back-propagation algorithym 
    """

    def __init__(self, Path:str):
        if (exists(Path) and Path.split(".")[-1] == "xml") == False:
            # Replace with my error handler
            raise KeyError("Must be a valid path with file")
        content = open(Path, "r", encoding="utf-8").read()

        self.elements:dict = {}
        current_path:list[str] = []   # Responsable in see each element should have the value

        # regex pieces to read each tag and its propeties
        tag_re = re.compile(r"<\s*(/?)\s*([\w:.-]+)([^>]*?)(/?)\s*>", re.DOTALL)
        attr_re = re.compile(r'([\w:.-]+)\s*=\s*"([^"]*)"')

        def set_path(object, value, path):
            """
            Set value in current element based in its path
            """
            if len(path) == 1: # Check if reaches the end of the path
                key = path[0]
                # change to list if not a list and have more of same itens
                if key in object:
                    content = [object[key], value] if type(object[key]) != list else object[key] + [value]
                    object[key] = content
                else:
                    object[key] = value
                return object

            object[path[0]] = set_path(object[path[0]], value, path[1:])
            return object

        def get_props(attrs:str) -> dict:
            """
            Get all the propeties inside the element and return as a dict
            """
            props:dict = {}
            for key, val in attr_re.findall(attrs):
                props[key] = val
            return props

        def append_element(name:str, attrs:str):
            """
            Append the element inside the dictionary based on hierarchy
            """
            nonlocal current_path

            # Check if has any propety inside <a {class}> and store crude (key:value)
            element_dict = get_props(attrs)

            self.elements = set_path(self.elements, element_dict, current_path + [name])

        def append_value(value:str):
            """
            Append a pure text value in current element as "value"
            """
            nonlocal current_path
            self.elements = set_path(self.elements, value, current_path + ["value"])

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
                current_path = current_path[:-1]
                continue

            # Check if is begin of element
            append_element(name, attrs)
            current_path.append(name)

            # Check if is an non nest field element so remove from path
            if selfclose:
                current_path = current_path[:-1]

        # Garbage Collector
        del (current_path, content, pos)

    def find_element(self, by:By, object=None, type_src:Optional[list | str]=[]) -> Optional[str | int | list | ReferenceError]:
        """
        Find element can look for an element using two ways, by **Path** and by **Value or Attribute** (the difference between value and attribute is
        one return content inside target element and other return the entire element). The paramters are:\n
            > by: type of search method (Path, Name, Attribute) **USE By CLASS INSTED**.
            > type_src: depending on search method can expect or a single value if by == (Name/Attribute) or path if by == Path.
        """

        if type(type_src) == str:  element = type_src
        if type(type_src) == list: path = type_src
        object = self.elements if object == None else object

        # Algorithm to look for values in each ramification and return a list of it (uses Deapth breath search algorithm)
        results_value_search:list = []
        results_path_search:list = []
        def value_search(target, object, path=[]):
            nonlocal results_value_search, results_path_search

            if target in object and type(object) == dict:
                nonlocal by
                to_send = object if by == By.attribute else object[target]
                results_value_search += to_send if type(object[target]) == list else [to_send]
                results_path_search += [path + [target]]
                return True

            for key, ind in zip(object, range(len(object))):
                if type(object) == str: return False
                value_search(
                    target, 
                    object[key if type(object)==dict else ind],
                    path + [key] if type(object)==dict else path[:-1] + [path[-1] + ("[%s]" % str(ind))]
                )

            return False

        # Algorhitm to get value from current path (uses back-propagation as based algorithm)
        def path_search(path, object):
            has_index = path[0][-3:] == "[%s]" % path[0][-2:-1]
            element = path[0][:len(path[0])-3] if has_index else path[0]
            index = int(path[0][-2:-1]) if has_index else 0

            if len(path) == 1 and path[0] in object:
                return object[element]

            if element in object:
                return path_search(path[1:], (object[element] if not has_index else object[element][index]))
            
            # Replace with my error handler
            return (ReferenceError("Path or last value not founded"), [])

        if by in [By.name, By.attribute]:
            # DBS algorithm
            (results_value_search, results_path_search) = ([], [])
            value_search(element, object)
            return (results_value_search, results_path_search)

        elif by == By.path:
            # Back propagation algorithm
            return path_search(path, object)

    def set_element(self, value, path) -> object:
        """
        Set element function uses same approach as Search by Path function, but insted of return value it modifies the
        entire element chain of values based on new value. The paramters expeted are:\n
            > value: what is the new value to set (Can be any type).
            > path: where is this new value will be located (**WARNING** You must specify exactly where is the value, function do not indentify single dicts)
        """
        def caller(value, path, object):
            if path[0] in object:
                if len(path) == 1:
                    if "value" in object[path[0]]:
                        object[path[0]]["value"] = value
                    else:
                        object[path[0]] = value
                    return object
                
                object[path[0]] = caller(value, path[1:], object[path[0]])
                return object

        self.elements = caller(value, path, self.elements)