#!/usr/bin/env python3
import argparse
import os
import re
import time
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Comment
from Levenshtein import ratio
import requests
import urllib3

_CLEAN_TARGET_RE = re.compile(r"^[A-Za-z0-9._~:/@-]+$")

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
IGNORE_HEADERS = {"date", "etag", "connection", "content-length", "content-type", "keep-alive"}
URL_ATTRS: dict[str, tuple[str, ...]] = {
    "a": ("href",),
    "area": ("href",),
    "link": ("href",),
    "img": ("src", "data-src"),
    "script": ("src",),
    "iframe": ("src",),
    "source": ("src",),
    "video": ("src", "poster"),
    "audio": ("src",),
    "embed": ("src",),
    "object": ("data",),
    "form": ("action",),
    "base": ("href",),
}
s = requests.Session()


def load(filename):
    if not filename:
        return []

    if os.path.exists(filename):
        with open(filename) as f:
            return [x.strip() for x in f if x.strip()]
    return filename.split(",")


def is_url_from_same_domain(url, allowed):
    u = urlsplit(url)    
    url = u.netloc.split(":")[0]
    return url in allowed


def browse_urls_search_urls(url, allowed_domains):
    urls_to_parse = [url]
    urls_parsed: set[str] = set()
    found_urls_tree: dict[str, list[str]] = {}
    found_urls: list[str] = []
    all_urls = []

    while len(urls_to_parse) > 0:
        url = urls_to_parse.pop(0)
        res = request("GET", url)

        raw_extracted = extract_urls_from_page(res.text, base_url=url)
        extracted_urls = [item["url"] for item in raw_extracted if item["raw"] != "/" and is_url_from_same_domain(item["url"], allowed_domains)]

        filtered_urls = get_url_without_filename(extracted_urls)
        all_urls = all_urls + extracted_urls

        found_urls_tree[url] = filtered_urls
        found_urls = found_urls + filtered_urls
        urls_parsed.add(url)

        for next_url in filtered_urls:
            if next_url not in urls_parsed:
                urls_to_parse.append(next_url)

    return all_urls, list(set(found_urls))


def extract_urls_from_page(
    html: str,
    base_url: str,
    *,
    tag_attrs: dict[str, tuple[str, ...]] = URL_ATTRS,
    deduplicate: bool = True,
) -> list[dict[str, str]]:
    """Extract and resolve URLs from HTML elements into full URLs."""
    soup = BeautifulSoup(html, "html.parser")

    # Respect <base href="..."> if present on the page.
    base_tag = soup.find("base", href=True)
    effective_base = urljoin(base_url, base_tag["href"].strip()) if base_tag else base_url

    results: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()

    for tag_name, attrs in tag_attrs.items():
        for tag in soup.find_all(tag_name):
            for attr in attrs:
                raw_val = tag.get(attr)
                if not raw_val:
                    continue

                # Handle list values (e.g., BeautifulSoup multi-valued attributes).
                candidates = raw_val if isinstance(raw_val, list) else [raw_val]
                for item in candidates:
                    cleaned = item.strip()
                    if not cleaned or cleaned.startswith(("#", "javascript:", "mailto:", "tel:")):
                        continue

                    resolved = urljoin(effective_base, cleaned)
                    entry = {
                        "tag": tag_name,
                        "attr": attr,
                        "raw": cleaned,
                        "url": resolved,
                    }

                    key = (tag_name, attr, resolved)
                    if deduplicate:
                        if key in seen:
                            continue
                        seen.add(key)

                    results.append(entry)

            # Also parse srcset ("url 1x, url 2x" or "url 800w") on tags that support it.
            if tag.has_attr("srcset"):
                for part in tag["srcset"].split(","):
                    candidate = part.strip().split()
                    if not candidate:
                        continue
                    raw_src = candidate[0].strip()
                    if not raw_src:
                        continue
                    resolved = urljoin(effective_base, raw_src)
                    key = (tag_name, "srcset", resolved)
                    if deduplicate and key in seen:
                        continue
                    if deduplicate:
                        seen.add(key)
                    results.append({
                        "tag": tag_name,
                        "attr": "srcset",
                        "raw": raw_src,
                        "url": resolved,
                    })

    return results


def extract_html_comments(html: str) -> list[str]:
    """Extract HTML comments from raw HTML markup."""
    soup = BeautifulSoup(html, "html.parser")

    comments: list[str] = []
    for node in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment_text = str(node).strip()
        if comment_text:
            comments.append(comment_text)

    return list(set(comments))


def get_root_urls(urls):
    tmp_urls = []
    for url in urls:
        u = urlsplit(url)
        tmp_urls.append(f"{u.scheme}://{u.netloc}/")
    return list(set(tmp_urls))

def get_ip_and_domains(urls):
    tmp_urls = []
    for url in urls:
        u = urlsplit(url)
        tmp_urls.append(u.netloc.split(":")[0])
    return list(set(tmp_urls))


def get_url_without_filename(urls):
    tmp_urls = []
    for url in urls:
        u = urlsplit(url)
        tmp_urls.append(f"{u.scheme}://{u.netloc}{os.path.dirname(u.path).rstrip('/')}/")
    return list(set(tmp_urls))


def watch_headers(url):
    res = request("GET", url)
    interesting_headers = ['server', 'set-cookie']

    found_headers = []

    for header in res.headers:
        if header.lower() in interesting_headers or header.lower()[0:2] == "x-":
            found_headers.append(f"{header}: {res.headers[header]}")

    return found_headers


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
            i += 1
            j += 1
        elif cur_lines[j] in ref_lines[i + 1 :]:
            # A line from ref was removed.
            result.append(f"- {ref_lines[i]}")
            i += 1
        elif ref_lines[i] in cur_lines[j + 1 :]:
            # A line was added in cur.
            result.append(f"+ {cur_lines[j]}")
            j += 1
        else:
            # Line was modified in place.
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
        result += f"{reference_res.status_code} => {res.status_code}\n"

    if reference_res.text != res.text:
        result += f"Content changed (len {len(reference_res.text)} => {len(res.text)})\n"

    headers1 = reference_res.headers
    headers2 = res.headers

    all_headers = set(headers1.keys()) | set(headers2.keys())

    for header in sorted(all_headers):
        if header.lower() in IGNORE_HEADERS:
            continue

        value1 = headers1.get(header)
        value2 = headers2.get(header)

        if value1 is None:
            result += f"Header added   {header}: {value2}\n"
        elif value2 is None:
            result += f"Header deleted {header}: {value1}\n"
        elif value1 != value2:
            result += f"Header changed {header}: {value1} => {value2}\n"

    if reference_res.text != res.text and res.text:
        percent = ratio(reference_res.text, res.text) * 100

        if percent > 75:
            result += f"\nBEGIN DIFF\n{diff_strings(reference_res.text, res.text)}\nEND DIFF\n"
        else:
            if len(res.text) < 500:
                result += f"\nBEGIN CONTENT\n{res.text}\nEND CONTENT\n"
            else:
                result += f"\nContent length: {len(res.text)}\nDiff percentage: {percent:.2f}\n"

    return result


def test_methods(url):

    results = []        
    reference_res = request("GET", url)

    for method in ["HEAD", "POST", "TRACE", "OPTIONS"]:
        res = request(method, url)

        result = compare_requests(reference_res, res)
        if result:
            results.append(f"{method} {url}\n{result}")

    return results



def fix_urls(urls):
    return [url.rstrip("/") + "/" for url in urls]


def extract_urls_from_robots(robots_text: str, base_url: str) -> tuple[list[str], list[str]]:
    urls: list[str] = []
    comments: list[str] = []

    for line in robots_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("#"):
            comments.append(stripped[1:].strip())
            continue

        if ":" not in stripped:
            continue

        key, value = stripped.split(":", 1)
        key_lower = key.strip().lower()
        target = value.strip()

        if "user-agent" in key_lower:
            continue

        if "sitemap" in key_lower:
            comments.append(stripped)
            continue

        if target == "/":
            continue

        if target and _CLEAN_TARGET_RE.match(target):
            urls.append(urljoin(base_url, target))

    return urls, comments


def compare_lists(list_a, list_b):
    set_a = set(list_a)
    set_b = set(list_b)

    added = set_b - set_a
    deleted = set_a - set_b
    duplicate = set_a & set_b

    return added, duplicate, deleted


def merge_lists(list_a, list_b):
    tmp = list(list_a) + list(list_b)
    return list(set(tmp))


parser = argparse.ArgumentParser()
parser.add_argument("-u", "--urls", required=True, help="Target URL or file of URLs")
parser.add_argument("-d", "--delay", type=int, default=200, help="Delay in ms between two requests")
args = parser.parse_args()

urls = load(args.urls)
urls = fix_urls(urls)
root_urls = get_root_urls(urls)
ip_and_domains = get_ip_and_domains(urls)

delay = args.delay / 1000
default_filter = f"-t 1 -p {delay} -H 'User-Agent: Mozilla/5.0'"


print(f"Loaded {len(urls)} URLs")

if "N" != input("\nAnalyze robots.txt (Y/N) [Y]: ").upper():
    nb_found = 0

    for url in root_urls:
        res = request("GET", urljoin(url, "robots.txt"))

        if res.text:
            nb_found += 1

            robots_urls, comments = extract_urls_from_robots(res.text, base_url=url)
            added, duplicate, deleted = compare_lists(urls, robots_urls)

            print(f"[*] {url}")
            print(f"Found {len(robots_urls)} URLs, {len(added)} new")
            print("\n".join(robots_urls))
            
            if comments:
                comments_text = "\n".join(comments)
                print(f"\nBEGIN COMMENTS\n{comments_text}\nEND COMMENTS")


    if nb_found > 0:
        root_urls = get_root_urls(urls)
    else:
        print("[-] No robots.txt file found")


if "N" != input("\nAnalyze sitemap.xml (Y/N) [Y]: ").upper():
    nb_found = 0

    for url in root_urls:
        full_url = urljoin(url, "sitemap.xml")
        res = request("GET", full_url)

        if res.text:
            nb_found += 1

            print(f"[*] {full_url}")
            print(res.text)


if "N" != input("\nSearch URLs recursively (Y/N) [Y]: ").upper():
    
    for url in root_urls:

        all_urls, found_urls = browse_urls_search_urls(url, ip_and_domains)
        
        if all_urls:
            added, duplicate, deleted = compare_lists(urls, found_urls)
        
            print(f"[*] {url}")
            print(f"Found {len(found_urls)} URLs, {len(added)} new")
            print("\n".join(found_urls))
            print()
            #print("\n".join(all_urls))


if "N" != input("\nRun whatweb on root URLs (Y/N) [Y]: ").upper():
    
    for url in root_urls:
        found_headers = watch_headers(url)

        if found_headers:
            print(f"[*] {url}")
            print("\n".join(found_headers))
            print()

        cmd = f"whatweb {url}"
        print(cmd)
        os.system(cmd)


if "N" != input("\nTest HTTP methods (Y/N) [Y]: ").upper():

    for url in urls:
        result = test_methods(url)

        if result:
            print(f"\n[*] Target: {url}\n")
            print("\n".join(result))


if "N" != input("\nTest parameters (Y/N) [Y]: ").upper():
    wordlist = input("Wordlist [burp-parameter-names.txt]: ").strip()
    wordlist = "burp-parameter-names.txt" if not wordlist else wordlist

    filters = input(f"ffuf filters [{default_filter}]: ").strip() or default_filter
    
    for url in urls:
        cmd = f"ffuf -u {url}?FUZZ=FUZZ -d FUZZ=FUZZ -w {wordlist} {filters} 2>/dev/null"
        print(cmd)
        os.system(cmd)


if "N" != input("\nDirectory bruteforcing (Y/N) [Y]: ").upper():
    wordlist = input("Wordlist [web_best.txt]: ").strip()
    wordlist = "web_best.txt" if not wordlist else wordlist
    filters = input(f"ffuf filters [{default_filter}]: ").strip() or default_filter
    
    for url in urls:
        cmd = f"ffuf -u {url}FUZZ -w {wordlist} {filters} 2>/dev/null"
        print(cmd)
        os.system(cmd)


if "N" != input("\nSearch HTML comments (Y/N) [Y]: ").upper():
    for url in urls:
        res = request("GET", url)
        comments = extract_html_comments(res.text)

        if comments:
            print(f"[*] {url}")
            print("\n".join(comments))

print()
print("All done.")
