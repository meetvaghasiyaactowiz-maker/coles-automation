import json
from parsel import Selector
import requests
import gzip
import hashlib
import re
import random
from curl_data import curl_data
from urllib.parse import unquote
import os
from config import *
from concurrent.futures import ThreadPoolExecutor


def fileOperation(data,filename,type,operation):
    filename = filename + "."+type
    if type in ["text","txt","html","py"]:
        if operation in ["w","a","wb"]:
            with open(filename,operation,encoding="utf-8") as f:
                f.write(data)
        elif operation in ["r","rb"]:
            with open(filename,operation,encoding="utf-8") as f:
                return f.read()
    elif type  == "json":
        if operation == "w":
            with open(filename,operation,encoding="utf-8") as f:
                json.dump(data,f,ensure_ascii=False)
        elif operation == "r":
            with open(filename,operation,encoding="utf-8") as f:
                return json.load(f)


def extractJsonDataFromHtml(data,tag,attribute,value):
    try:
        root = Selector(data)
        jsondata = root.xpath(f'//{tag}[contains(@{attribute},"{value}")]').getall()
        final_data =[]
        for each_el in jsondata:
            final_data.append(json.loads((each_el.text_content()).strip()))
        return {
                "is_success" : True,
                "data" : final_data,
                "error" : None

                }
    except Exception as e:
        return {
                "is_success" : False,
                "data" : [],
                "error" : f"Error : {e}"
            }


def getPageDataWithAnyMethod(method,url,params=None,cookies=None,headers=None,json_data=None):
    response = requests.request(method,url, params=params,cookies=cookies,headers=headers,json=json_data)
    if response.status_code == 200:
        return {
                "status": response.status_code,
                "is_success": True,
                "body": response.content,
                "error": None
            }
    else:
        return {
                "status": response.status_code,
                "is_success": False,
                "body": response.content,
                "error": "SOMETHING_WENT_WRONG"
            }


def write_html_direct_gzip(html_data, gz_file="output.html.gz"):
    os.chdir(page_save_path)
    with gzip.open(gz_file, "wt", encoding="utf-8") as f:
        f.write(html_data)
    return gz_file


def read_html_direct_gzip(gz_file="output.html.gz"):
    with gzip.open(gz_file, "rt", encoding="utf-8") as f:
        return f.read()


def encode_data(data):
    encodedata = data.encode()
    hash_url = hashlib.sha256(encodedata)
    hex_dig = hash_url.hexdigest()
    filename = hex_dig + ".json.gz"  
    return filename


def getUserAgent():
    os.chdir(chrome_path)
    list_of_userAgent = (fileOperation(None,"chrome","txt","r")).split("\n")
    return random.choice(list_of_userAgent)


def get_flatten_jmespaths(obj, current_path=""):
    paths = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            safe_key = f'"{key}"' if "-" in key or " " in key else key
            new_path = f"{current_path}.{safe_key}" if current_path else safe_key
            paths.update(get_flatten_jmespaths(value, new_path))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            new_path = f"{current_path}[{i}]"
            paths.update(get_flatten_jmespaths(item, new_path))
    else:
        paths[current_path] = obj
    return paths


def jmespath_to_nested(data):
    result = {}


    for key, value in data.items():
        parts = re.split(r'\.(?![^\[]*\])', key)  # split by dot but ignore inside []


        current = result


        for i, part in enumerate(parts):
            match = re.match(r'([^\[]+)\[(\d+)\]', part)


            if match:
                name, index = match.groups()
                index = int(index)


                if name not in current:
                    current[name] = []


                while len(current[name]) <= index:
                    current[name].append({})


                if i == len(parts) - 1:
                    current[name][index] = value
                else:
                    if not isinstance(current[name][index], dict):
                        current[name][index] = {}
                    current = current[name][index]


            else:
                if i == len(parts) - 1:
                    current[part] = value
                else:
                    if part not in current:
                        current[part] = {}
                    current = current[part]


    return result


def getDetailsFromJson(fname,param,data,querys):
    new_dict = {}
    # print(data)
    path_map = get_flatten_jmespaths(data)
    param_data = get_flatten_jmespaths(param)
    # print(path_map)
    print(param_data)


    for key,value in param_data.items():
        for pk,pv in path_map.items():
            # print(pv,type(pv))
            if str(value) == str(pv):
                print(pv)
                new_dict[key] = pk
                break
    # new_dict = jmespath_to_nested(new_dict)
    new_data =f"""\n\ndef {fname}(apijson):\n\tparams={param}\n"""

    for key,val in new_dict.items():
        new_data = new_data + f"""\tparams["{key.replace('.','"]["')}"] = jmespath.search("{val}",apijson)\n"""


    new_data=new_data+f"""\t{querys}\n\treturn json.loads(response)"""
    # print(new_data)
    return new_data


def curl_convter(fileNames=None):
    try:
        fileOperation(None,"test","json","w")
        functionName = "functionName"
        Response =[]
        # while True:
        for curlbase in curl_data:
            json_data_pattern = r'data-raw\s+.({[^\']+)'
            url_pattern = r"curl\s+'(http[^\']+)"
            url= re.findall(url_pattern,curlbase)
            json_data = re.findall(json_data_pattern,curlbase)
            pattern = r"-H\s+'([^:]+):\s*([^']+)"
            headers = dict(re.findall(pattern, curlbase))
            cookies_pattern = r"b\s+'([^']+)"
            cookie_raw_data = (re.findall(cookies_pattern,curlbase))
            cookies={}
            if cookie_raw_data:
                for each_cookies in str(cookie_raw_data[0]).split(";"):
                    eachCookiesEquals = each_cookies.split("=")
                    cookies[eachCookiesEquals[0].strip()] = unquote(eachCookiesEquals[1])
            params = {}
            request_url=url[0]
            if '?' in url[0]:
                ex_params = (str(url[0]).split('?'))
                request_url = ex_params[0]
                for eachAnds in ex_params[-1].split("&"):
                    eachEquals= eachAnds.split("=")
                    params[eachEquals[0]] = unquote(eachEquals[1])
            data =None
            if json_data:
                data = json_data[0]


            if data:
                request_url_data =f"requests.post('{request_url}',headers=headers,cookies=cookies,json=json_data,params=params)"
            else:
                request_url_data =f"requests.get('{request_url}',headers=headers,cookies=cookies,params=params)"
                
            Response.append({
                "cookies":cookies,
                "headers": headers,
                "params": params if params else None,
                "json_data":data if data else None,
                "request_data" :request_url_data
            })
            
        #    print(Response)
        readjsondata = fileOperation(None,"test","json","r")
        if readjsondata:
            read_data = json.loads(readjsondata)
            read_data.extend(Response)
            fileOperation(read_data,"test","json","w")
        else:  
            fileOperation(Response,"test","json","w")
        # Response.append(final_data)
    except Exception as e:
        print(f"Error: {e}")


def create_function_based_on_curl_data(functionName,val=0):
    if fileOperation(None,"test","json","r"):
        data = json.loads(fileOperation(None,"test","json","r"))
        cookies = data[int(val)].get("cookies")
        headers = data[int(val)].get("headers")
        params = data[int(val)].get("params")
        json_data = data[int(val)].get("json_data")
        request_data = data[int(val)].get("request_data")


        new_data = f"""\n\ndef {functionName}():\n\tcookies={cookies}\n\theaders={headers}\n\tparams={params}\n\tjson_data={json_data}\n\tresponse={request_data}\n\tif response.status_code == 200:\n\t\t return response.text """
        fileOperation(new_data,"functions","py","a")


def getJemspath(data,searchvalues):
    flatten_data = get_flatten_jmespaths(data)
    final_json =[]
    if isinstance(searchvalues,dict):
        for key,value in searchvalues.items():
            values =[]
            for pk, pv in flatten_data.items():
                if str(value) == str(pv):
                    values.append(pk)

            final_json.append({
                str(key) : values


            })
    elif isinstance(searchvalues,str):
        values=[]
        for key,value in flatten_data.items():
            if (searchvalues) == str(value):
                values.append(key)


        final_json.append(values)


    return final_json


def run_threads(functionName,listofdata,maxWorker):
    with ThreadPoolExecutor(max_workers=maxWorker) as e:
        e.map(functionName,listofdata)

