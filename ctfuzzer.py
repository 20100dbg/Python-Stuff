#!/usr/bin/env python3
import argparse
import os
import requests
import time
from urllib.parse import urljoin

parser = argparse.ArgumentParser()
parser.add_argument("-u", "--urls", required=True, help="URL or file of URL to try")
parser.add_argument("-p", "--params", default="/home/marty/tools/wordlists/SecLists/Discovery/Web-Content/burp-parameter-names.txt", help="Wordlist or parameter list 'param1,param2'")
parser.add_argument("-v", "--value", default="id", help="Value to use with param fuzzing")
parser.add_argument("-d", "--delay", type=float, default=0.2)
args = parser.parse_args()

def load(filename):
    if not filename:
        return []

    if os.path.exists(filename):
        with open(filename) as f:
            return [x.strip() for x in f if x.strip()]
    else:
        return filename.split(',')

urls = load(args.urls)
params = load(args.params)

IGNORE_HEADERS = {"date", "etag", "connection", "content-length", "content-type"}

s = requests.Session()

def ffuf(url, paramater_wordlist):
    cmd = f"ffuf -u {url}?FUZZ=FUZZ -d FUZZ=FUZZ -w {paramater_wordlist} -s"
    print(cmd)
    os.system(cmd)

def request(method, url, **kwargs):
    res = s.request(method, url, timeout=5, allow_redirects=False, **kwargs)
    
    #print(f"[{res.status_code}] {method:4} {url}")
    
    time.sleep(args.delay)
    return res

def compare(reference_res, res):
    result = ""
    if reference_res.status_code != res.status_code:
        result += f"{reference_res.status_code} => {res.status_code} \n"

    if reference_res.text != res.text:
        result += f"Content changed (len {len(reference_res.text)} => {len(res.text)}) \n"

    headers1 = reference_res.headers
    headers2 = res.headers

    all_headers = set(headers1.keys()) | set(headers2.keys())

    for header in sorted(all_headers):
        if header.lower() in IGNORE_HEADERS:
            continue

        value1 = headers1.get(header)
        value2 = headers2.get(header)

        if value1 is None:
            result += f"Header added   {header}: {value2} \n"
        elif value2 is None:
            result += f"Header deleted {header}: {value1} \n"
        elif value1 != value2:
            result += f"Header changed {header}: {value1} => {value2} \n"

    if reference_res.text != res.text and res.text:
        result += f"BEGIN CONTENT\n{res.text}\nEND CONTENT\n"

    return result

for url in urls:
    print(f"\n[*] Target: {url} \n")

    reference_res = request("GET", url)

    for method in ["HEAD", "POST", "TRACE", "OPTIONS"]:
        res = request(method, url)

        result = compare(reference_res, res)
        if result:
            print(f"{method} {url}\n{result}")

    if args.params and os.path.exists(args.params):
        print(f"Now running FFUF")
        ffuf(url, args.params)

    """
    for param in params:
        res = request("POST", url + f"?{param}={args.value}", params={param: args.value})

        result = compare(reference_res, res)
        if result:
            print(f"{url} {param}\n{result}")
    """

