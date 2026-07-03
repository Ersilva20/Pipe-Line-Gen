from enum import Enum
from colorama import Fore
from typing import Optional
from requests import post, get
from requests.models import Response

url_route = "http://127.0.0.1:5000/%s"

RESET = "\033[0m"
WHITE = "\033[37m"

http_codes = {
    100: [Fore.GREEN, "Continue", "success"],
    101: [Fore.GREEN, "Switching Protocols", "success"],
    102: [Fore.GREEN, "Processing", "success"],
    103: [Fore.GREEN, "Early Hints", "success"],
    200: [Fore.GREEN, "OK", "success"],
    201: [Fore.GREEN, "Created", "success"],
    202: [Fore.GREEN, "Accepted", "success"],
    203: [Fore.GREEN, "Non-Authoritative Information", "success"],
    204: [Fore.GREEN, "No Content", "success"],
    205: [Fore.GREEN, "Reset Content", "success"],
    206: [Fore.GREEN, "Partial Content", "success"],
    207: [Fore.GREEN, "Multi-Status", "success"],
    208: [Fore.GREEN, "Already Reported", "success"],
    300: [Fore.GREEN, "Multiple Choices", "success"],
    301: [Fore.YELLOW, "Moved Permanently", "warning"],
    302: [Fore.YELLOW, "Found", "warning"],
    303: [Fore.YELLOW, "See Other", "warning"],
    304: [Fore.YELLOW, "Not Modified", "warning"],
    305: [Fore.YELLOW, "Use Proxy", "warning"],
    307: [Fore.YELLOW, "Temporary Redirect", "warning"],
    308: [Fore.YELLOW, "Permanent Redirect", "warning"],
    400: [Fore.RED, "Bad Request", "failed"],
    401: [Fore.RED, "Unauthorized", "failed"],
    402: [Fore.RED, "Payment Required", "failed"],
    403: [Fore.RED, "Forbidden", "failed"],
    404: [Fore.RED, "Not Found", "failed"],
    405: [Fore.RED, "Method Not Allowed", "failed"],
    406: [Fore.RED, "Not Acceptable", "failed"],
    407: [Fore.RED, "Proxy Authentication Required", "failed"],
    408: [Fore.RED, "Request Timeout", "failed"],
    409: [Fore.RED, "Conflict", "failed"],
    410: [Fore.RED, "Gone", "failed"],
    411: [Fore.RED, "Length Required", "failed"],
    412: [Fore.RED, "Precondition Failed", "failed"],
    413: [Fore.RED, "Payload Too Large", "failed"],
    414: [Fore.RED, "URI Too Long", "failed"],
    415: [Fore.RED, "Unsupported Media Type", "failed"],
    416: [Fore.RED, "Range Not Satisfiable", "failed"],
    417: [Fore.RED, "Expectation Failed", "failed"],
    418: [Fore.RED, "I'm a teapot", "failed"],
    421: [Fore.RED, "Misdirected Request", "failed"],
    422: [Fore.RED, "Unprocessable Content", "failed"],
    423: [Fore.RED, "Locked", "failed"],
    424: [Fore.RED, "Failed Dependency", "failed"],
    425: [Fore.RED, "Too Early", "failed"],
    426: [Fore.RED, "Upgrade Required", "failed"],
    428: [Fore.RED, "Precondition Required", "failed"],
    429: [Fore.RED, "Too Many Requests", "failed"],
    431: [Fore.RED, "Request Header Fields Too Large", "failed"],
    451: [Fore.RED, "Unavailable For Legal Reasons", "failed"],
    500: [Fore.RED, "Internal Server Error", "failed"],
    501: [Fore.RED, "Not Implemented", "failed"],
    502: [Fore.RED, "Bad Gateway", "failed"],
    503: [Fore.RED, "Service Unavailable", "failed"],
    504: [Fore.RED, "Gateway Timeout", "failed"],
    505: [Fore.RED, "HTTP Version Not Supported", "failed"],
    506: [Fore.RED, "Variant Also Negotiates", "failed"],
    507: [Fore.RED, "Insufficient Storage", "failed"],
    508: [Fore.RED, "Loop Detected", "failed"],
    510: [Fore.RED, "Not Extended", "failed"],
    511: [Fore.RED, "Network Authentication Required", "failed"]
}

def posts_testes(url, method="get", body=None, return_body:bool=False) -> Optional[int | tuple]:
    if method == "get":
        r = get(url_route % url)
    elif method == "post":
        r = post(url_route % url, json=body)
    else:
        raise NameError("You forgotten to choose between get or post")

    return r.status_code if not return_body else (r.status_code, r.json())

def show_message(code, name):
    infos = http_codes[code]
    color = infos[0]
    message = infos[1]
    status = infos[2]
    print(f"{color} {status} - {WHITE}The {name} route returned {color}{code}{RESET} meaning: {color}{message}.")

def start():
    # Request all the models
    (code, param) = posts_testes("get_models", "get", return_body=True)
    show_message(code, "get_models")

    # Check model information
    (code, param) = posts_testes("get_model_detail", "post", return_body=True, body={"mdl_id": 1})
    show_message(code, "get_model_detail")

    # create_model
    param["mdl"]["engine"]["user_name"]["value"] = "user_modify"
    param["mdl"]["infos"]["model_name"]["value"] = "MY MODEL"
    new_col = param["co"]
    show_message(posts_testes("create_model", "post", body=param), "create_model")

    # get_models
    show_message(posts_testes("get_models"), "get_models")

    # get_model_info
    param = {"index":1}
    show_message(posts_testes("get_model_info", "post", param), "get_model_info")

    # delete_mode
    param = {"index":0}
    show_message(posts_testes("delete_model", "post", param), "delete_model")

r="Y"
while r != "N":
    start()
    r = input(f"{RESET}\nWant try again? [Y] or [N] \n -> {RESET}")
    print(f"{"#"*50}\n")