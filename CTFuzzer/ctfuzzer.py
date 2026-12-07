#!/usr/bin/env python3
import argparse
import os
import re
import requests
import time
import urllib3
from urllib.parse import urljoin
from urllib3.exceptions import InsecureRequestWarning
from urllib.parse import urlsplit
from Levenshtein import ratio


urllib3.disable_warnings(InsecureRequestWarning)
IGNORE_HEADERS = {"date", "etag", "connection", "content-length", "content-type", "keep-alive"}
s = requests.Session()


def load(filename):
    if not filename:
        return []

    if os.path.exists(filename):
        with open(filename) as f:
            return [x.strip() for x in f if x.strip()]
    else:
        return filename.split(',')


def keep_root_urls(urls):
    tmp_urls = []

    for url in urls:
        u = urlsplit(url)
        tmp_urls.append(u.scheme + "://" + u.netloc)

    return list(set(tmp_urls))


def request(method, url, **kwargs):
    res = s.request(method, url, timeout=2, allow_redirects=False, verify=False, **kwargs)
        
    time.sleep(delay)
    return res


def diff_strings(ref: str, cur: str) -> str:
    ref_lines = ref.splitlines()
    cur_lines = cur.splitlines()

    result = []
    i = j = 0

    while i < len(ref_lines) and j < len(cur_lines):
        if ref_lines[i] == cur_lines[j]:
            #result.append(f"  {ref_lines[i]}")
            i += 1
            j += 1
        elif cur_lines[j] in ref_lines[i + 1 :]:
            # A line from ref was removed
            result.append(f"- {ref_lines[i]}")
            i += 1
        elif ref_lines[i] in cur_lines[j + 1 :]:
            # A line was added in cur
            result.append(f"+ {cur_lines[j]}")
            j += 1
        else:
            # Line was modified in place
            result.append(f"- {ref_lines[i]}")
            result.append(f"+ {cur_lines[j]}")
            i += 1
            j += 1

    while i < len(ref_lines):
        result.append(f"- {ref_lines[i]}")
        i += 1

    while j < len(cur_lines):
        result.append(f"+ {cur_lines[j]}")
        j += 1

    return "\n".join(result) + ("\n" if result else "")


def compare_requests(reference_res, res):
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
        percent = ratio(reference_res.text, res.text) * 100

        if percent > 75:
            result += f"\nBEGIN DIFF\n{diff_strings(reference_res.text, res.text)}\nEND DIFF\n"
        else:
            if len(res.text) < 500:
                result += f"\nBEGIN CONTENT\n{res.text}\nEND CONTENT\n"
            else:
                result += f"\nContent length: {len(res.text)}\nDiff percentage: {percent}\n"

    return result


def test_methods(urls):
    for url in urls:
        print(f"\n[*] Target: {url} \n")

        reference_res = request("GET", url)

        for method in ["HEAD", "POST", "TRACE", "OPTIONS"]:
            res = request(method, url)

            result = compare_requests(reference_res, res)
            if result:
                print(f"{method} {url}\n{result}")


def test_params(urls, params, filters="", default_value=None):
    default_value = "FUZZ" if not default_value else default_value
    for url in urls:
        cmd = f"ffuf -u {url}?FUZZ=FUZZ -d FUZZ=FUZZ -w {params} {filters} 2>/dev/null"
        print(cmd)
        os.system(cmd)


def whatweb(urls):
    urls = keep_root_urls(urls)
    for url in urls:
        cmd = f"whatweb --url {url}"
        print(cmd)
        os.system(cmd)

def ffuf(urls, wordlist, filters=""):
    for url in urls:
        cmd = f"ffuf -u {url}FUZZ -w {wordlist} {filters} 2>/dev/null"
        print(cmd)
        os.system(cmd)

def fix_urls(urls):
    return [url.rstrip('/') + "/" for url in urls]



parser = argparse.ArgumentParser()
parser.add_argument("-u", "--urls", required=True, help="URL or file of URL to try")
parser.add_argument("-d", "--delay", type=int, default=200, help="Delay in ms between two requests")
args = parser.parse_args()

urls = load(args.urls)
urls = fix_urls(urls)
delay = args.delay / 1000
default_filter = f"-t 1 -p {delay}"

print(f"Loaded {len(urls)} URLs")

if "N" != input("\nwhatweb on the root URLs (Y/N) [Y] ").upper():
    whatweb(urls)

if "N" != input("\nTest methods (Y/N) [Y] ").upper():
    test_methods(urls)

if "N" != input("\nTest params (Y/N) [Y] ").upper():
    params = input("Select wordlist or type list of params (ex: p1,p2,p3) [burp-parameter-names.txt] ")
    params = "/home/marty/tools/wordlists/SecLists/Discovery/Web-Content/burp-parameter-names.txt" if not params else params
    params = load(params)

    filter = default_filter = input(f"ffuf filters (ex: -fs 100 -fc 405 -t 1 -p {delay}) [{default_filter}]").strip() or default_filter
    test_params(urls, params, filter)

if "N" != input("\nTest web_best (Y/N) [Y] ").upper():
    wordlist = "/home/marty/tools/wordlists/web_best.txt"
    filter = default_filter = input(f"ffuf filters (ex: -fs 100 -fc 405 -t 1 -p {delay}) [{default_filter}]").strip() or default_filter
    ffuf(urls, wordlist, filter)

